import pathlib
import sqlite3
import tempfile
import unittest

from core import CDC


class ReplicationRecoveryTests(unittest.TestCase):
    def test_batch_failure_rolls_back_data_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            cdc = CDC(pathlib.Path(directory))
            try:
                cdc.put('baseline', 'preserved')
                self.assertEqual(cdc.replicate(), 1)
                checkpoint = cdc.dst.execute('SELECT seq FROM checkpoint WHERE id=1').fetchone()[0]
                cdc.put('first', 'one')
                cdc.put('second', 'two')
                with cdc.dst:
                    cdc.dst.execute('''CREATE TRIGGER injected_failure BEFORE INSERT ON records
                        WHEN NEW.id = 'second' BEGIN
                        SELECT RAISE(ABORT, 'injected replica write failure'); END''')
                with self.assertRaisesRegex(sqlite3.IntegrityError, 'injected replica write failure'):
                    cdc.replicate()
                self.assertEqual(cdc.view(), {'baseline': 'preserved'})
                self.assertEqual(cdc.dst.execute('SELECT seq FROM checkpoint WHERE id=1').fetchone()[0], checkpoint)
                with cdc.dst:
                    cdc.dst.execute('DROP TRIGGER injected_failure')
            finally:
                cdc.close()

            recovered = CDC(pathlib.Path(directory))
            try:
                self.assertEqual(recovered.replicate(), 2)
                self.assertEqual(recovered.view(), {'baseline': 'preserved', 'first': 'one', 'second': 'two'})
                self.assertEqual(recovered.replicate(), 0)
            finally:
                recovered.close()

    def test_nonexistent_delete_does_not_create_change(self):
        with tempfile.TemporaryDirectory() as directory:
            cdc = CDC(pathlib.Path(directory))
            try:
                cdc.delete('missing')
                self.assertEqual(cdc.replicate(), 0)
                self.assertEqual(cdc.view(), {})
            finally:
                cdc.close()


if __name__ == '__main__':
    unittest.main()
