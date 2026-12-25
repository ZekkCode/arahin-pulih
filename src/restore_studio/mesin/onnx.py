"""Memilih mesin untuk model ONNX: cpu, directml (GPU AMD/Intel/NVIDIA di Windows), atau cuda (NVIDIA, mis. Kaggle T4)."""
import json

from .. import jalur

PROVIDER = {
    "cpu": ["CPUExecutionProvider"],
    "directml": ["DmlExecutionProvider", "CPUExecutionProvider"],
    "cuda": ["CUDAExecutionProvider", "CPUExecutionProvider"],
}
NAMA_PROVIDER = {"CPUExecutionProvider": "cpu", "DmlExecutionProvider": "directml", "CUDAExecutionProvider": "cuda"}


def tersedia() -> list[str]:
    import onnxruntime as ort
    ada = ort.get_available_providers()
    return [NAMA_PROVIDER[p] for p in ada if p in NAMA_PROVIDER]


def pilih(minta: str = "auto") -> str:
    """'auto' = cuda kalau ada; kalau tidak, pakai hasil benchmark lokal (directml vs cpu); default cpu."""
    ada = tersedia()
    if minta != "auto":
        if minta not in ada:
            raise RuntimeError(f"Mesin ONNX '{minta}' tidak tersedia di sini. Tersedia: {', '.join(ada)}")
        return minta
    if "cuda" in ada:
        return "cuda"
    if jalur.BENCHMARK_LOKAL.exists():
        try:
            b = json.loads(jalur.BENCHMARK_LOKAL.read_text(encoding="utf-8"))
            terbaik = b.get("rekomendasi", {}).get("onnx")
            if terbaik in ada:
                return terbaik
        except Exception:
            pass
    return "cpu"


def sesi(model_path, mesin: str, thread: int):
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    so.intra_op_num_threads = thread
    so.log_severity_level = 3
    if mesin == "directml":
        # syarat DirectML dari dokumentasi onnxruntime
        so.enable_mem_pattern = False
        so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    return ort.InferenceSession(str(model_path), so, providers=PROVIDER[mesin])
