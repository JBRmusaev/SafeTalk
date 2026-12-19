class SafeTalkRelayAudio extends AudioWorkletProcessor {
    constructor() {
        super();
        this.packet = new DataView(new ArrayBuffer(641));
        this.packet.setUint8(0, 1);
        this.count = 0;
        this.phase = 0;
        this.sum = 0;
        this.samples = 0;
    }

    process(inputs) {
        const channel = inputs[0]?.[0];
        if (!channel) return true;

        for (const sample of channel) {
            this.sum += sample;
            this.samples++;
            this.phase += 16000;
            if (this.phase < sampleRate) continue;

            this.phase -= sampleRate;
            const average = Math.max(-1, Math.min(1, this.sum / this.samples));
            this.packet.setInt16(1 + this.count * 2, Math.round(average * 32767), true);
            this.sum = 0;
            this.samples = 0;
            if (++this.count === 320) {
                this.port.postMessage(this.packet.buffer, [this.packet.buffer]);
                this.packet = new DataView(new ArrayBuffer(641));
                this.packet.setUint8(0, 1);
                this.count = 0;
            }
        }

        return true;
    }
}

registerProcessor("safetalk-relay-audio", SafeTalkRelayAudio);
