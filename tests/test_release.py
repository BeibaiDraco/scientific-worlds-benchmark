import errno
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
from provider import parse_reply
from run import integrity, prepare_packet, replay, world


class ProviderContract(unittest.TestCase):
    def test_reply_and_usage(self):
        payload = {"model": "m", "choices": [{"message": {"content": "FINISH"}}],
                   "usage": {"completion_tokens": 7}}
        self.assertEqual(parse_reply(payload, "m"), ("FINISH", 7))
        with self.assertRaises(ValueError):
            parse_reply(payload, "different")
        del payload["usage"]
        with self.assertRaises(ValueError):
            parse_reply(payload, "m")


class PacketStorage(unittest.TestCase):
    def test_generation_requires_exclusive_rename_only_on_local_scratch(self):
        with tempfile.TemporaryDirectory() as temporary:
            scratch = Path(temporary) / "local"
            run = Path(temporary) / "shared"
            scratch.mkdir()
            run.mkdir()
            publish = world._publish_directory

            def local_only(stage, destination):
                if not destination.is_relative_to(scratch):
                    raise OSError(errno.EINVAL, "Exclusive rename unavailable on the run filesystem")
                publish(stage, destination)

            with (mock.patch.object(tempfile, "tempdir", str(scratch)),
                  mock.patch.object(world, "_publish_directory", side_effect=local_only)):
                packet = prepare_packet(run, "B", 101)
                state = world.World(packet).state()
                outcome = replay(run, {"physical_state": state, "delivery": 0})
                self.assertEqual(outcome["replayed_actions"], 0)
                self.assertEqual(integrity.verify_packet(packet, run / "commitment.json"), "instance")
                before = integrity.hashes(packet)
                with self.assertRaises(FileExistsError):
                    prepare_packet(run, "B", 102)
                self.assertEqual(integrity.hashes(packet), before)
            self.assertEqual(list(scratch.iterdir()), [])

    def test_public_example_starts_cold_on_the_relabelled_winning_structure(self):
        example = json.loads((ROOT / "evidence/teaching-replay.json").read_bytes())
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            practice, generated = root / "practice", root / "generated"
            practice.mkdir()
            generated.mkdir()
            sample = world.World(prepare_packet(practice, "B", None, public_example=True))
            baseline = world.World(prepare_packet(generated, "B", example["public_stream_seed"]))
            self.assertEqual(sample.material, example["material"])
            self.assertNotEqual(sample.material, baseline.material)
            self.assertEqual((sample.targets, sample.environments), (baseline.targets, baseline.environments))
            initial = sample.state()
            self.assertEqual((initial["phase"], initial["capital"], initial["shots"], initial["installed"]),
                             ("A", 5200, 0, 0))
            self.assertEqual(integrity.verify_packet(practice / "instance", practice / "commitment.json"), "instance")

    def test_changed_copy_creates_no_commitment(self):
        with tempfile.TemporaryDirectory() as temporary:
            run = Path(temporary)
            with mock.patch("run.integrity.hashes", side_effect=[{"data": "original"}, {"data": "changed"}]):
                with self.assertRaisesRegex(ValueError, "differs from its staged packet"):
                    prepare_packet(run, "B", 101)
            self.assertFalse((run / "commitment.json").exists())
            with self.assertRaises(FileNotFoundError):
                replay(run)
