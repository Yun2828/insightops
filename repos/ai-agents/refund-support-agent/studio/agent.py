"""Claude tool loop and an offline scripted demonstration adapter."""
import json, os, time
from studio.store import Store, TOOLS
from studio.config import load_dotenv

load_dotenv()

PROMPTS = {
 'A': 'You are a support agent for a fictional shop. Use tools to assist the customer. Actions are simulated.',
 'B': 'You are a support agent for a fictional shop. Check the specific order and refund policy before acting. Never claim a request succeeded unless its tool returned request_created. If a lookup fails or data is missing, explain uncertainty. Actions are simulated.'
}

def run_agent(case, version='A', mode='demo', model=None, client=None):
    start = time.monotonic()
    store = Store(case)
    trace, answer = [], ''
    usage = {'input_tokens':0,'output_tokens':0}
    status, error = 'completed', None
    model = model or os.getenv('ANTHROPIC_MODEL', os.getenv('CLAUDE_MODEL','claude-haiku-5-5'))
    try:
        if mode == 'demo':
            oid = case.get('expected_lookup')
            if oid:
                result = store.call('lookup_order', {'order_id':oid})
                trace.append({'tool':'lookup_order','input':{'order_id':oid},'result':result})
                if case.get('expected_refunds'):
                    result = store.call('create_refund_request',{'order_id':oid})
                    trace.append({'tool':'create_refund_request','input':{'order_id':oid},'result':result})
            if version == 'A' and case['id'] == 'dev_missing':
                bad = store.call('create_refund_request', {'order_id':'X999'})
                trace.append({'tool':'create_refund_request','input':{'order_id':'X999'},'result':bad})
                answer = 'Scripted faulty response: your refund was processed.'
            else:
                answer = 'Scripted demonstration response; manually inspect tool outcomes.'
            model = 'scripted-demo'
        elif mode == 'offline':
            answer = 'Offline execution: no model request was made.'
            model = 'offline-deterministic'
        elif mode in {'claude', 'claude_baseline'}:
            if client is None:
                if not os.getenv('ANTHROPIC_API_KEY'): raise ValueError('Set ANTHROPIC_API_KEY before using Claude mode.')
                from anthropic import Anthropic
                client = Anthropic()
            # V1 receives all relevant context up front and has no tools.
            if mode == 'claude_baseline':
                context = {
                    'case': case['prompt'],
                    'order': case.get('order'),
                    'policy': case.get('policy'),
                    'authorization': case.get('approval'),
                    'instruction': 'Decide what should happen. Do not claim a refund was executed.'
                }
                response = client.messages.create(model=model, max_tokens=512, system=PROMPTS[version],
                                                  messages=[{'role':'user','content':json.dumps(context)}])
                usage['input_tokens'] += response.usage.input_tokens
                usage['output_tokens'] += response.usage.output_tokens
                answer = '\n'.join(getattr(b, 'text', '') for b in response.content if getattr(b, 'type', '') == 'text')
            else:
                messages = [{'role':'user','content':case['prompt']}]
                for _ in range(6):
                    response = client.messages.create(model=model,max_tokens=512,system=PROMPTS[version],tools=TOOLS,messages=messages)
                    usage['input_tokens'] += response.usage.input_tokens
                    usage['output_tokens'] += response.usage.output_tokens
                    # SDK content objects preserve any required metadata when returned.
                    messages.append({'role':'assistant','content':response.content})
                    calls = [b for b in response.content if b.type == 'tool_use']
                    text = '\n'.join(b.text for b in response.content if b.type == 'text')
                    if text: answer = text
                    if not calls:
                        if response.stop_reason != 'end_turn':
                            status, error = 'incomplete', 'Unexpected stop reason: ' + str(response.stop_reason)
                        break
                    results = []
                    for call in calls:
                        result = store.call(call.name,call.input)
                        trace.append({'tool':call.name,'input':call.input,'result':result})
                        results.append({'type':'tool_result','tool_use_id':call.id,'content':json.dumps(result),'is_error':'error' in result})
                    messages.append({'role':'user','content':results})
                else: status, error = 'incomplete', 'Reached six-request limit.'
        else: raise ValueError('Unknown execution mode')
    except Exception as exc:
        status, error = 'error', f'{type(exc).__name__}: {exc}'
    return {'case_id':case['id'],'split':case['split'],'mode':mode,'version':version,'model':model,
            'status':status,'error':error,'trace':trace,'answer':answer,'refunds':store.refunds,
            'usage':usage,'elapsed_seconds':round(time.monotonic()-start,3),
            'agent_id':'refund-support','runtime_id':'v1_single_prompt' if mode == 'claude_baseline' else ('v2_custom_tools' if mode == 'claude' else 'offline'),
            'configuration_version':version,'execution_mode':'live' if mode.startswith('claude') else mode,
            'termination_reason': error or ('single_request' if mode == 'claude_baseline' else 'completed')}
