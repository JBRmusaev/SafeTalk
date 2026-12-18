let socket = null;
let peer = null;
let localStream = null;
let pendingCandidates = [];

const localVideo = document.getElementById("localVideo");
const remoteVideo = document.getElementById("remoteVideo");
const statusText = document.getElementById("status");

const config = {
    iceServers: [
        { urls: "stun:stun.l.google.com:19302" }
    ]
};


async function createRoom() {
    try {
        const response = await fetch("/rooms", {
            method: "POST"
        });

        if (!response.ok) {
            throw new Error("Не удалось создать комнату");
        }

        const data = await response.json();

        document.getElementById("inviteLink").value =
            data.invite_link;

        await joinRoom(data.room_id);
    } catch (error) {
        statusText.textContent = error.message;
    }
}


async function joinRoom(roomId) {
    if (socket || localStream) return;

    try {
        statusText.textContent = "Подключение...";

        localStream = await navigator.mediaDevices.getUserMedia({
            video: true,
            audio: true
        });

        localVideo.srcObject = localStream;

        const protocol =
            location.protocol === "https:" ? "wss:" : "ws:";

        socket = new WebSocket(
            `${protocol}//${location.host}/ws/${roomId}`
        );

        createPeerConnection();

        socket.onopen = () => {
            statusText.textContent = "Ожидание собеседника";
        };

        let queue = Promise.resolve();

        socket.onmessage = (event) => {
            queue = queue
                .then(() => handleMessage(JSON.parse(event.data)))
                .catch((error) => {
                    console.error(error);
                    statusText.textContent = "Ошибка соединения";
                });
        };

        socket.onclose = () => {
            endCall();
            statusText.textContent = "Соединение закрыто";
        };

        socket.onerror = () => {
            statusText.textContent = "Ошибка WebSocket";
        };

    } catch (error) {
        endCall();
        statusText.textContent = error.message;
    }
}


function createPeerConnection() {
    peer = new RTCPeerConnection(config);

    localStream.getTracks().forEach(track => {
        peer.addTrack(track, localStream);
    });

    peer.ontrack = (event) => {
        remoteVideo.srcObject = event.streams[0];
    };

    peer.onicecandidate = (event) => {
        if (event.candidate) {
            send({
                type: "candidate",
                candidate: event.candidate
            });
        }
    };

    peer.onconnectionstatechange = () => {
        if (peer?.connectionState === "connected") {
            statusText.textContent = "Звонок начался";
        }

        if (peer?.connectionState === "failed") {
            statusText.textContent = "Не удалось установить видеосвязь";
        }
    };
}


async function handleMessage(data) {
    if (!peer) return;

    switch (data.type) {
        case "ready":
            const offer = await peer.createOffer();

            await peer.setLocalDescription(offer);

            send({
                type: "offer",
                offer: peer.localDescription
            });

            break;

        case "offer":
            await peer.setRemoteDescription(data.offer);
            await addPendingCandidates();

            const answer = await peer.createAnswer();

            await peer.setLocalDescription(answer);

            send({
                type: "answer",
                answer: peer.localDescription
            });

            break;

        case "answer":
            await peer.setRemoteDescription(data.answer);
            await addPendingCandidates();

            break;

        case "candidate":
            if (peer.remoteDescription) {
                await peer.addIceCandidate(data.candidate);
            } else {
                pendingCandidates.push(data.candidate);
            }

            break;

        case "user_left":
            peer.close();
            remoteVideo.srcObject = null;
            pendingCandidates = [];

            createPeerConnection();

            statusText.textContent =
                "Собеседник покинул комнату";

            break;
    }
}


async function addPendingCandidates() {
    for (const candidate of pendingCandidates) {
        await peer.addIceCandidate(candidate);
    }

    pendingCandidates = [];
}


function send(data) {
    if (socket?.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify(data));
    }
}


function endCall() {
    if (peer) {
        peer.close();
        peer = null;
    }

    if (socket) {
        socket.onclose = null;
        socket.close();
        socket = null;
    }

    if (localStream) {
        localStream.getTracks().forEach(track => track.stop());
        localStream = null;
    }

    pendingCandidates = [];

    localVideo.srcObject = null;
    remoteVideo.srcObject = null;

    statusText.textContent = "Звонок завершён";
}


function toggleMic() {
    localStream?.getAudioTracks().forEach(track => {
        track.enabled = !track.enabled;
    });
}


function toggleCamera() {
    localStream?.getVideoTracks().forEach(track => {
        track.enabled = !track.enabled;
    });
}


const roomId = new URLSearchParams(location.search).get("room");

if (roomId) {
    document.getElementById("roomId").value = roomId;
}