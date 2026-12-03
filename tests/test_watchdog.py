import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qnx_trace_benchmark import run_benchmark
from qnx_watchdog import HeartbeatSample, evaluate_ipc_window, load_csv_trace
from simulate_telemetry import run_simulation


class TestQnxWatchdog(unittest.TestCase):
    def test_nominal_window(self):
        samples = [
            HeartbeatSample("can-brake-0", 1, 140.0, 500.0, 18.2),
            HeartbeatSample("can-brake-0", 2, 165.0, 500.0, 19.0),
            HeartbeatSample("can-brake-0", 3, 152.0, 500.0, 18.5),
        ]
        res = evaluate_ipc_window(samples)
        self.assertEqual(res["status"], "NOMINAL")
        self.assertEqual(res["deadlineMisses"], 0)
        self.assertEqual(res["sequenceGaps"], 0)

    def test_flags_hard_deadline_miss_and_sequence_gap(self):
        samples = [
            HeartbeatSample("steer-act-1", 10, 180.0, 300.0, 31.0),
            HeartbeatSample("steer-act-1", 12, 410.0, 300.0, 62.5),
        ]
        res = evaluate_ipc_window(samples)
        self.assertEqual(res["status"], "CRITICAL_FAULT")
        self.assertEqual(res["deadlineMisses"], 1)
        self.assertEqual(res["sequenceGaps"], 1)
        self.assertTrue(any("HARD_DEADLINE_MISS" in a for a in res["alerts"]))

    def test_flags_high_jitter_without_deadline_miss(self):
        samples = [
            HeartbeatSample("lidar-sync", 1, 50.0, 800.0, 20.0),
            HeartbeatSample("lidar-sync", 2, 420.0, 800.0, 44.0),
        ]
        res = evaluate_ipc_window(samples, max_jitter_us=250.0)
        self.assertEqual(res["status"], "DEGRADED")
        self.assertEqual(res["deadlineMisses"], 0)
        self.assertAlmostEqual(res["jitterUs"], 370.0)

    def test_simulator_produces_expected_scenario_states(self):
        nom = run_simulation("nominal")
        jit = run_simulation("jitter")
        flt = run_simulation("fault")
        self.assertEqual(nom["status"], "NOMINAL")
        self.assertEqual(jit["status"], "DEGRADED")
        self.assertEqual(flt["status"], "CRITICAL_FAULT")
        self.assertGreaterEqual(flt["deadlineMisses"], 1)

    def test_empty_window_returns_no_signal(self):
        res = evaluate_ipc_window([])
        self.assertEqual(res["status"], "NO_SIGNAL")
        self.assertEqual(res["sampleCount"], 0)
        self.assertEqual(res["deadlineMisses"], 0)

    def test_multi_channel_interleaved_sequences_stay_nominal(self):
        samples = [
            HeartbeatSample("can-brake-0", 1, 120.0, 500.0, 15.0),
            HeartbeatSample("steer-act-1", 10, 145.0, 300.0, 20.0),
            HeartbeatSample("can-brake-0", 2, 130.0, 500.0, 15.5),
            HeartbeatSample("steer-act-1", 11, 155.0, 300.0, 21.0),
        ]
        res = evaluate_ipc_window(samples, max_jitter_us=250.0)
        self.assertEqual(res["status"], "NOMINAL")
        self.assertEqual(res["sequenceGaps"], 0)
        self.assertEqual(res["deadlineMisses"], 0)

    def test_csv_trace_ingestion_and_benchmark(self):
        trace_file = Path(__file__).resolve().parents[1] / "data" / "qnx8_can_sample_trace.csv"
        samples = load_csv_trace(trace_file)
        self.assertEqual(len(samples), 8)
        bench = run_benchmark(trace_file)
        self.assertEqual(bench["nominal"]["status"], "NOMINAL")
        self.assertEqual(bench["fault_injected"]["status"], "CRITICAL_FAULT")
        self.assertEqual(bench["fault_injected"]["deadlineMisses"], 1)
        self.assertEqual(bench["fault_injected"]["sequenceGaps"], 1)

    def test_negative_latency_is_clamped_to_zero(self):
        samples = [HeartbeatSample("can-brake-0", 1, -12.5, 500.0, 10.0)]
        res = evaluate_ipc_window(samples)
        self.assertEqual(res["maxLatencyUs"], 0.0)
        self.assertEqual(res["jitterUs"], 0.0)


if __name__ == "__main__":
    unittest.main()
