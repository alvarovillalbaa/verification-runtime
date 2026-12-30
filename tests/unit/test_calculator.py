"""T1 pure bounded arithmetic and complete trace identity expectations."""

from copy import deepcopy
import hashlib
import unittest

from verification_runtime.bound import canonical_json
from verification_runtime.calculator import execute_program, verify_trace


def request(program=None, states=None, initial=0):
    return {"schema":"calculator-trace-input/v1","request_id":"authored",
            "initial":initial,"program":program if program is not None else
            [{"operation":"add","operand":1},{"operation":"add","operand":1}],
            "states":states if states is not None else [0,1,2]}


class CalculatorTests(unittest.TestCase):
    def test_valid_complete_trace_and_true_reference(self):
        report=verify_trace(request())
        self.assertTrue(report['accepted']);self.assertTrue(report['outcome_correct'])
        self.assertTrue(report['process_valid']);self.assertEqual(report['reference_states'],[0,1,2])

    def test_wrong_steps_can_cancel_into_correct_answer(self):
        report=verify_trace(request(states=[0,0,2]))
        self.assertTrue(report['outcome_correct']);self.assertFalse(report['process_valid'])
        self.assertFalse(report['accepted']);self.assertEqual([r['valid'] for r in report['steps']],[False,False])

    def test_local_validity_does_not_hide_an_earlier_wrong_step(self):
        report=verify_trace(request(states=[0,2,3]))
        self.assertEqual([r['valid'] for r in report['steps']],[False,True])
        self.assertFalse(report['outcome_correct']);self.assertFalse(report['accepted'])
        self.assertEqual(report['steps'][1]['expected_after_from_stated_before'],3)

    def test_redundant_valid_steps_remain_valid(self):
        program=[{'operation':'add','operand':0},{'operation':'mul','operand':1},
                 {'operation':'add','operand':1},{'operation':'sub','operand':1}]
        self.assertTrue(verify_trace(request(program,[2,2,2,3,2],2))['accepted'])

    def test_wrong_initial_is_separate_even_if_later_steps_and_answer_match(self):
        report=verify_trace(request([{'operation':'mul','operand':0}],[99,0]))
        self.assertTrue(report['outcome_correct']);self.assertTrue(report['steps'][0]['valid'])
        self.assertFalse(report['initial_matches']);self.assertFalse(report['process_valid'])

    def test_exact_signed_division_and_nonintegral_candidate_step(self):
        self.assertEqual(execute_program(-8,[{'operation':'div','operand':2}]),[-8,-4])
        report=verify_trace(request([{'operation':'add','operand':1},{'operation':'div','operand':2}],[1,3,1],1))
        self.assertTrue(report['outcome_correct']);self.assertFalse(report['process_valid'])
        self.assertEqual(report['steps'][1]['reason'],'nonintegral_division')
        self.assertIsNone(report['steps'][1]['expected_after_from_stated_before'])

    def test_source_task_failures_reject_before_grading(self):
        for program in ([{'operation':'div','operand':0}],[{'operation':'div','operand':2}],
                        [{'operation':'mul','operand':1000}], [{'operation':'eval','operand':0}]):
            initial=1_000_000 if program[0]['operation']=='mul' else 1
            with self.assertRaises(ValueError):execute_program(initial,program)

    def test_native_types_bounds_and_field_sets_are_strict(self):
        bad=[]
        for key,value in [('initial',True),('states',[0,True,2]),('states',(0,1,2)),
                          ('states',[0,1]),('request_id',' '),('request_id','x'*257),
                          ('request_id','\ud800'),('program',[]),('program',[{'operation':'add','operand':True}])]:
            item=request();item[key]=value;bad.append(item)
        item=request();item['oracle']=True;bad.append(item)
        item=request();item['program'][0]['extra']=1;bad.append(item)
        item=request();item['states'][0]=1_000_001;bad.append(item)
        for item in bad:
            with self.subTest(item=repr(item)),self.assertRaises(ValueError):verify_trace(item)

    def test_complete_request_identity_changes_with_context(self):
        original=request();report=verify_trace(original)
        self.assertEqual(report['request_sha256'],hashlib.sha256(canonical_json(original).encode()).hexdigest())
        for key,value in [('request_id','different'),('states',[0,0,2]),('initial',1),
                          ('program',[{'operation':'add','operand':0},{'operation':'add','operand':2}])]:
            item=deepcopy(original);item[key]=value
            self.assertNotEqual(verify_trace(item)['request_sha256'],report['request_sha256'])

    def test_report_and_input_are_detached(self):
        original=request();saved=deepcopy(original);report=verify_trace(original)
        report['reference_states'][0]=99;report['configuration']['max_operations']=0
        self.assertEqual(original,saved)
        self.assertTrue(verify_trace(original)['accepted'])
        self.assertEqual(verify_trace(original)['configuration']['max_operations'],32)


if __name__=='__main__':unittest.main()
