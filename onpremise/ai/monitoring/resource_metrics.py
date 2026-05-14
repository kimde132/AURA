from __future__ import annotations

import os
import threading
import time
import warnings

import psutil
from prometheus_client import Gauge
from utils.logger import get_logger


try:
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message="The pynvml package is deprecated.*",
            category=FutureWarning,
        )
        import pynvml
except Exception:  # noqa: BLE001 - resource monitoring must never block AI startup.
    pynvml = None


logger = get_logger(__name__)


system_cpu_percent = Gauge(
    "system_cpu_percent",
    "System-wide CPU usage percent.",
)

system_ram_percent = Gauge(
    "system_ram_percent",
    "System-wide RAM usage percent.",
)

system_ram_used_mb = Gauge(
    "system_ram_used_mb",
    "System-wide used RAM in megabytes.",
)

process_cpu_percent = Gauge(
    "process_cpu_percent",
    "AI process CPU usage percent.",
)

process_ram_used_mb = Gauge(
    "process_ram_used_mb",
    "AI process resident memory usage in megabytes.",
)

gpu_util_percent = Gauge(
    "gpu_util_percent",
    "NVIDIA GPU utilization percent.",
)

gpu_memory_used_mb = Gauge(
    "gpu_memory_used_mb",
    "NVIDIA GPU used memory in megabytes.",
)

gpu_memory_total_mb = Gauge(
    "gpu_memory_total_mb",
    "NVIDIA GPU total memory in megabytes.",
)

gpu_memory_percent = Gauge(
    "gpu_memory_percent",
    "NVIDIA GPU memory usage percent.",
)

gpu_temperature_celsius = Gauge(
    "gpu_temperature_celsius",
    "NVIDIA GPU temperature in Celsius.",
)


_collector_started = False
_collector_lock = threading.Lock()


def _collect_cpu_ram_metrics(process: psutil.Process) -> None:
    virtual_memory = psutil.virtual_memory()

    system_cpu_percent.set(psutil.cpu_percent(interval=None))
    system_ram_percent.set(virtual_memory.percent)
    system_ram_used_mb.set(virtual_memory.used / (1024 * 1024))

    process_cpu_percent.set(process.cpu_percent(interval=None))
    process_ram_used_mb.set(process.memory_info().rss / (1024 * 1024))


def _init_gpu_handle():
    if pynvml is None:
        logger.warning("[Monitoring] pynvml is not available. GPU metrics are disabled.")
        return None

    try:
        pynvml.nvmlInit()
        return pynvml.nvmlDeviceGetHandleByIndex(0)
    except Exception as exc:  # noqa: BLE001
        logger.warning("[Monitoring] Failed to initialize NVML. GPU metrics are disabled: %s", exc)
        return None


def _collect_gpu_metrics(gpu_handle) -> bool:
    try:
        utilization = pynvml.nvmlDeviceGetUtilizationRates(gpu_handle)
        memory = pynvml.nvmlDeviceGetMemoryInfo(gpu_handle)
        temperature = pynvml.nvmlDeviceGetTemperature(
            gpu_handle,
            pynvml.NVML_TEMPERATURE_GPU,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("[Monitoring] Failed to collect GPU metrics. GPU metrics are disabled: %s", exc)
        return False

    memory_used_mb = memory.used / (1024 * 1024)
    memory_total_mb = memory.total / (1024 * 1024)

    gpu_util_percent.set(utilization.gpu)
    gpu_memory_used_mb.set(memory_used_mb)
    gpu_memory_total_mb.set(memory_total_mb)
    gpu_memory_percent.set((memory_used_mb / memory_total_mb) * 100 if memory_total_mb > 0 else 0)
    gpu_temperature_celsius.set(temperature)
    return True


def _collect_resource_metrics(interval_seconds: int) -> None:
    process = psutil.Process(os.getpid())
    process.cpu_percent(interval=None)
    psutil.cpu_percent(interval=None)

    gpu_handle = _init_gpu_handle()
    gpu_enabled = gpu_handle is not None

    while True:
        try:
            _collect_cpu_ram_metrics(process)
        except Exception as exc:  # noqa: BLE001
            logger.exception("[Monitoring] Failed to collect CPU/RAM metrics.")

        if gpu_enabled:
            gpu_enabled = _collect_gpu_metrics(gpu_handle)

        time.sleep(interval_seconds)


def start_resource_metrics_collector(interval_seconds: int = 2) -> None:
    global _collector_started

    with _collector_lock:
        if _collector_started:
            return

        collector_thread = threading.Thread(
            target=_collect_resource_metrics,
            args=(interval_seconds,),
            daemon=True,
        )
        collector_thread.start()
        _collector_started = True
