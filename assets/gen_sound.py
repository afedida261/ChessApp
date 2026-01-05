import wave
import math
import struct
import random

def generate_thock(filename="assets/move.wav", duration=0.15, frequency=150, sample_rate=44100):
    n_samples = int(duration * sample_rate)
    max_amplitude = 32767
    
    with wave.open(filename, 'w') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 2 bytes per sample
        wav_file.setframerate(sample_rate)
        
        data = []
        for i in range(n_samples):
            t = float(i) / sample_rate
            
            # Simple "thock": Low frequency sine wave with fast exponential decay
            # Envelop: Fast attack, exponential decay
            
            # Attack (first 10ms)
            if t < 0.01:
                envelope = t / 0.01
            else:
                # Decay
                envelope = math.exp(-15 * (t - 0.01))
            
            # Base tone + some noise for "wood" texture
            value = math.sin(2 * math.pi * frequency * t) * envelope
            
            # Add some lower frequency component
            value += 0.5 * math.sin(2 * math.pi * (frequency * 0.5) * t) * envelope
            
            # Add slight noise
            noise = (random.random() - 0.5) * 0.2 * envelope
            value += noise
            
            # Clip and scale
            sample = int(max(min(value, 1.0), -1.0) * max_amplitude)
            data.append(struct.pack('<h', sample))
            
        wav_file.writeframes(b''.join(data))

if __name__ == "__main__":
    generate_thock()
    print("Generated assets/move.wav")
