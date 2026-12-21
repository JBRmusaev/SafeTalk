"use strict";

function createMediaRelay({socket, localStream, localVideo, remoteImage, sendSignal, onVideo, onAudioBlocked}) {
    const sampleRate = 16000;
    const frameSamples = 320;
    const mic = localStream?.getAudioTracks()[0];
    const canvas = document.createElement("canvas");
    const drawing = canvas.getContext("2d");
    // Keep enough room in the shared socket for audio and control messages.
    const videoBytesPerSecond = 170 * 1024;
    const videoBurst = 64 * 1024;
    const profiles = {
        camera: [
            { width: 352, height: 264, fps: 6, quality: 0.6 },
            { width: 640, height: 480, fps: 10, quality: 0.68 }
        ],
        screen: [
            { width: 640, height: 480, fps: 3, quality: 0.7 },
            { width: 960, height: 720, fps: 5, quality: 0.76 }
        ]
    };
    let audio;
    let input;
    let encoder;
    let silentOutput;
    let playingAt = 0;
    let sendingVideo = false;
    let videoCredit = videoBurst;
    let creditUpdatedAt = performance.now();
    let nextFrameAt = 0;
    let lastCongestion = -Infinity;
    let videoWasOn = false;
    let remoteUrl;
    let stopped = false;

    function sendPacket(packet, limit) {
        if (!stopped && socket.readyState === WebSocket.OPEN && socket.bufferedAmount < limit) {
            socket.send(packet);
        }
    }

    async function initAudio() {
        try {
            audio = new AudioContext();
            audio.onstatechange = () => {
                if (!stopped) onAudioBlocked(audio.state !== "running");
            };
            onAudioBlocked(audio.state !== "running");

            if (!mic) return;
            await audio.audioWorklet.addModule("/assets/relay-audio.js");
            if (stopped) return;

            input = audio.createMediaStreamSource(new MediaStream([mic]));
            encoder = new AudioWorkletNode(audio, "safetalk-relay-audio");
            // Keep the processor active without playing the local microphone.
            silentOutput = audio.createGain();
            silentOutput.gain.value = 0;
            input.connect(encoder);
            encoder.connect(silentOutput);
            silentOutput.connect(audio.destination);
            encoder.port.onmessage = event => {
                if (mic.enabled && mic.readyState === "live") sendPacket(event.data, 64 * 1024);
            };
        } catch (error) {
            console.warn("SafeTalk relay audio initialization failed:", error);
        }
    }

    const videoTimer = window.setInterval(function () {
        const track = localVideo.srcObject?.getVideoTracks()[0];
        const videoOn = track?.enabled && track.readyState === "live";
        if (!videoOn) {
            if (videoWasOn) sendSignal({ type: "media-relay-video-off" });
            videoWasOn = false;
            return;
        }

        const now = performance.now();
        if (now < nextFrameAt || sendingVideo || socket.readyState !== WebSocket.OPEN ||
            localVideo.readyState < 2 || !localVideo.videoWidth) return;

        if (socket.bufferedAmount >= 8 * 1024) {
            lastCongestion = now;
            return;
        }

        const screen = localVideo.classList.contains("screen-mode");
        const profile = profiles[screen ? "screen" : "camera"][Number(now - lastCongestion >= 2500)];
        nextFrameAt = now + 1000 / profile.fps - 8;

        const scale = Math.min(1, profile.width / localVideo.videoWidth, profile.height / localVideo.videoHeight);
        const width = Math.max(1, Math.round(localVideo.videoWidth * scale));
        const height = Math.max(1, Math.round(localVideo.videoHeight * scale));
        if (canvas.width !== width || canvas.height !== height) {
            canvas.width = width;
            canvas.height = height;
        }
        drawing.drawImage(localVideo, 0, 0, width, height);
        sendingVideo = true;
        canvas.toBlob(function (image) {
            sendingVideo = false;
            if (stopped || !image || !track.enabled || track.readyState !== "live" ||
                localVideo.srcObject?.getVideoTracks()[0] !== track || socket.readyState !== WebSocket.OPEN) return;

            const encodedAt = performance.now();
            videoCredit = Math.min(videoBurst, videoCredit + (encodedAt - creditUpdatedAt) * videoBytesPerSecond / 1000);
            creditUpdatedAt = encodedAt;
            const packetSize = image.size + 1;
            if (packetSize > videoCredit || socket.bufferedAmount >= 8 * 1024) {
                lastCongestion = encodedAt;
                return;
            }
            socket.send(new Blob([new Uint8Array([2]), image]));
            videoCredit -= packetSize;
            videoWasOn = true;
        }, "image/jpeg", profile.quality);
    }, 16);

    function hideVideo() {
        if (remoteUrl) URL.revokeObjectURL(remoteUrl);
        remoteUrl = null;
        remoteImage.removeAttribute("src");
        remoteImage.classList.add("hidden");
        onVideo(false);
    }

    initAudio();

    return {
        async enableAudio() {
            if (audio?.state !== "closed") {
                try {
                    await audio?.resume();
                } catch (error) {
                    console.warn("SafeTalk relay audio could not start:", error);
                }
            }
        },
        hideVideo,
        receive(packet) {
            if (stopped || !packet.byteLength) return;
            const data = new DataView(packet);
            if (data.getUint8(0) === 2) {
                if (remoteUrl) URL.revokeObjectURL(remoteUrl);
                remoteUrl = URL.createObjectURL(new Blob([packet.slice(1)], { type: "image/jpeg" }));
                remoteImage.src = remoteUrl;
                remoteImage.classList.remove("hidden");
                onVideo(true);
                return;
            }

            if (data.getUint8(0) !== 1 || packet.byteLength !== 1 + frameSamples * 2 ||
                audio?.state !== "running") return;

            const now = audio.currentTime;
            if (playingAt > now + 0.18) return;
            if (playingAt < now) playingAt = now + 0.055;
            const buffer = audio.createBuffer(1, frameSamples, sampleRate);
            const samples = buffer.getChannelData(0);
            for (let i = 0; i < frameSamples; i++) {
                samples[i] = data.getInt16(1 + i * 2, true) / 32768;
            }
            const source = audio.createBufferSource();
            source.buffer = buffer;
            source.connect(audio.destination);
            source.start(playingAt);
            playingAt += buffer.duration;
        },
        stop() {
            stopped = true;
            window.clearInterval(videoTimer);
            hideVideo();
            encoder?.port.close();
            input?.disconnect();
            encoder?.disconnect();
            silentOutput?.disconnect();
            if (audio && audio.state !== "closed") audio.close().catch(() => {});
        }
    };
}
