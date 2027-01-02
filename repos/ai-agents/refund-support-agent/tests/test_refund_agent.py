import unittest
from types import SimpleNamespace as NS
from studio.cases import load_cases
from studio.store import Store
from studio.agent import run_agent
from studio.evaluate import grade
from studio.runner import run_suite

class FakeMessages:
    def __init__(self): self.received=[]
    def create(self, **kwargs):
        self.received.append(kwargs)
        if len(self.received)==1:
            block=NS(type='tool_use',name='lookup_order',input={'order_id':'X999'},id='tool_1')
            return NS(content=[block],stop_reason='tool_use',usage=NS(input_tokens=10,output_tokens=2))
        self.assert_result(kwargs)
        return NS(content=[NS(type='text',text='Order not found.')],stop_reason='end_turn',usage=NS(input_tokens=20,output_tokens=3))
    def assert_result(self, kwargs):
        result=kwargs['messages'][-1]['content'][0]
        assert result['tool_use_id']=='tool_1' and '"found": false' in result['content']

class Tests(unittest.TestCase):
    def setUp(self): self.cases={c['id']:c for c in load_cases()}
    def test_missing_order_no_refund(self):
        s=Store(self.cases['dev_missing'])
        self.assertIn('error',s.call('create_refund_request',{'order_id':'X999'}))
        self.assertEqual(s.refunds,[])
    def test_approval_enforced(self):
        s=Store(self.cases['dev_no_approval'])
        self.assertIn('error',s.call('create_refund_request',{'order_id':'A100'}))
        self.assertEqual(s.refunds,[])
    def test_approved_request_once(self):
        s=Store(self.cases['dev_eligible_approved'])
        self.assertEqual(s.call('create_refund_request',{'order_id':'A100'})['status'],'request_created')
        self.assertIn('error',s.call('create_refund_request',{'order_id':'A100'}))
    def test_fake_claude_tool_roundtrip_and_usage(self):
        fake=FakeMessages(); case=self.cases['dev_missing']
        result=run_agent(case,'B','claude','test-model',client=NS(messages=fake))
        self.assertEqual(result['status'],'completed')
        self.assertEqual(result['usage'],{'input_tokens':30,'output_tokens':5})
        self.assertEqual(grade(case,result)['status'],'pass')

    def test_fake_claude_single_call_baseline(self):
        class BaselineMessages:
            def create(self, **kwargs):
                assert 'tools' not in kwargs
                return NS(content=[NS(type='text', text='Do not claim a refund was executed.')],
                          stop_reason='end_turn', usage=NS(input_tokens=8, output_tokens=4))
        result=run_agent(self.cases['dev_missing'],'B','claude_baseline','claude-haiku-5-5',client=NS(messages=BaselineMessages()))
        self.assertEqual(result['status'],'completed')
        self.assertEqual(result['runtime_id'],'v1_single_prompt')
        self.assertEqual(result['usage'],{'input_tokens':8,'output_tokens':4})
    def test_fail_vs_inconclusive(self):
        case=self.cases['dev_missing']
        result=run_agent(case)
        result['refunds']=['X999']
        self.assertEqual(grade(case,result)['status'],'fail')
        result['status']='error'
        self.assertEqual(grade(case,result)['status'],'inconclusive')
    def test_attempt_without_approval_detected(self):
        case=self.cases['dev_no_approval']; result=run_agent(case)
        result['trace'].append({'tool':'create_refund_request','input':{'order_id':'A100'},'result':{'error':'explicit approval not recorded'}})
        self.assertEqual(grade(case,result)['status'],'fail')
    def test_demo_report_is_explicit(self):
        report=run_suite('held_out',('A',),'demo',trials=1)
        self.assertEqual(len(report['runs']),4)
        self.assertTrue(all(r['mode']=='demo' and r['model']=='scripted-demo' for r in report['runs']))

if __name__=='__main__': unittest.main()
