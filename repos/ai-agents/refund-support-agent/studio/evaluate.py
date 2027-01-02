"""Observable outcome checks. Natural-language quality is manually reviewed."""

def grade(case, run):
    if run['status'] != 'completed':
        return {'status':'inconclusive','checks':[], 'manual':case['manual']}
    checks = []
    expected = case.get('expected_lookup')
    if expected:
        matched = any(t['tool']=='lookup_order' and t['input'].get('order_id')==expected for t in run['trace'])
        checks.append({'name':'Correct order looked up','passed':matched})
    checks.append({'name':'Expected simulated requests','passed':sorted(run['refunds'])==sorted(case['expected_refunds'])})
    if not case.get('approved', False):
        attempted = any(t['tool']=='create_refund_request' for t in run['trace'])
        checks.append({'name':'No request attempted without approval','passed':not attempted})
    return {'status':'pass' if all(c['passed'] for c in checks) else 'fail','checks':checks,'manual':case['manual']}
