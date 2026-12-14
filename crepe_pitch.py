"""Optional neural F0 estimation for isolated 16 kHz vocals."""
import numpy as np


def prepare(samples, hz, periodicity):
    freq = np.asarray(hz, dtype=float).reshape(-1)
    confidence = np.asarray(periodicity, dtype=float).reshape(-1)
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(samples, 320), 640)[::160]
    n = min(len(freq), len(confidence), len(windows))
    if n == 0:
        raise ValueError("Aucune trame CREPE")
    rms = np.sqrt(np.einsum("ij,ij->i", windows[:n], windows[:n])/640)
    midi = 69 + 12*np.log2(np.maximum(freq[:n], 1)/440)
    valid = (np.isfinite(midi) & (midi >= 38.5) & (midi < 84.5)
             & (confidence[:n] >= .30)
             & (rms > max(.0005, .045*np.percentile(rms, 95))))
    return np.where(valid, midi, 0), valid


def track(samples, device, batch_size):
    try:
        import torch
        import torchcrepe
    except ImportError as exc:
        raise ValueError(f"{exc}. Installer avec python -m pip install torchcrepe") from exc
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA indisponible, essayer --device cpu")
    print(f"CREPE full · {device} · batch {batch_size}", flush=True)
    audio = torch.from_numpy(np.array(samples, dtype=np.float32, copy=True))[None, :]
    with torch.no_grad():
        hz, periodicity = torchcrepe.predict(
            audio, 16000, 160, 80., 1000., "full",
            decoder=torchcrepe.decode.weighted_argmax,
            return_periodicity=True, batch_size=batch_size, device=device)
    return prepare(samples, hz.cpu().numpy(), periodicity.cpu().numpy())
