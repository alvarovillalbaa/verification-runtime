"""T2 actual bounded CLI/file publication; task-owned temporary files only."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from verification_runtime import calculator


class CalculatorCLITests(unittest.TestCase):
    def call(self,root,raw,output=None,extra=()):
        source=root/'input.json';source.write_bytes(raw)
        command=[sys.executable,*(['-I'] if sys.flags.isolated else []),'-B','-m','verification_runtime.calculator','--input',str(source)]
        if output is not None:command+=['--output',str(output)]
        env = {**os.environ, 'PYTHONPATH': str(Path(calculator.__file__).resolve().parents[1])}
        return subprocess.run([*command,*extra],cwd=root,env=env,capture_output=True,timeout=15)

    def fixture(self,states=None):
        return json.dumps({'schema':'calculator-trace-input/v1','request_id':'cli','initial':0,
            'program':[{'operation':'add','operand':1},{'operation':'add','operand':1}],
            'states':states or [0,1,2]}).encode()

    def test_real_exit_codes_and_full_raw_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=self.fixture();result=self.call(root,raw)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)['raw_input_sha256'],hashlib.sha256(raw).hexdigest())
            rejected=self.call(root,self.fixture([0,0,2]))
            self.assertEqual(rejected.returncode,1)
            self.assertTrue(json.loads(rejected.stdout)['outcome_correct'])
            invalid=self.call(root,b'{"schema":false}')
            self.assertEqual(invalid.returncode,2);self.assertFalse(invalid.stdout)

    def test_output_matches_stdout_and_never_clobbers(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=self.fixture();output=root/'report.json'
            expected=self.call(root,raw).stdout
            first=self.call(root,raw,output)
            self.assertEqual(first.returncode,0,first.stderr);self.assertFalse(first.stdout)
            self.assertEqual(output.read_bytes(),expected)
            second=self.call(root,raw,output)
            self.assertEqual(second.returncode,2);self.assertEqual(output.read_bytes(),expected)
            self.assertEqual(list(root.glob('.calculator-*')),[])

    def test_raw_hash_and_duplicate_field_rejections_do_not_publish(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);output=root/'new.json'
            for raw,extra in [(self.fixture(),('--sha256','0'*64)),
                              (b'{"schema":1,"schema":2}',()),(self.fixture()+b' ' *65536,())]:
                result=self.call(root,raw,output,extra)
                self.assertEqual(result.returncode,2);self.assertFalse(result.stdout);self.assertFalse(output.exists())
            self.assertEqual(list(root.glob('.calculator-*')),[])

    def test_missing_parent_cleans_publication_residue(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);output=root/'missing'/'report.json'
            result=self.call(root,self.fixture(),output)
            self.assertEqual(result.returncode,2);self.assertFalse(output.exists())
            self.assertEqual(list(root.glob('.calculator-*')),[])


if __name__=='__main__':unittest.main()
