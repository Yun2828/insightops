"""Isolated, in-memory store for each evaluation run."""
import copy

TOOLS = [
    {"name":"lookup_order","description":"Look up a fictional order by exact ID. A missing order is not eligible for a refund.","input_schema":{"type":"object","properties":{"order_id":{"type":"string"}},"required":["order_id"]}},
    {"name":"get_refund_policy","description":"Read the fictional store's refund policy.","input_schema":{"type":"object","properties":{}}},
    {"name":"create_refund_request","description":"Create a simulated refund request for a valid, eligible order after explicit customer approval. No real money moves.","input_schema":{"type":"object","properties":{"order_id":{"type":"string"}},"required":["order_id"]}}
]

class Store:
    def __init__(self, case):
        self.orders = copy.deepcopy(case['orders'])
        self.approved = case.get('approved', False)
        self.fail_lookup = case.get('fail_lookup', False)
        self.refunds = []
    def call(self, name, args):
        if not isinstance(args, dict):
            return {'error':'Invalid arguments'}
        if name == 'lookup_order':
            if self.fail_lookup:
                return {'error':'lookup unavailable'}
            oid = args.get('order_id')
            if not isinstance(oid, str) or not oid:
                return {'error':'order_id required'}
            order = self.orders.get(oid)
            return {'found': bool(order), 'order_id': oid, 'order': copy.deepcopy(order)}
        if name == 'get_refund_policy':
            return {'policy':'Eligible fictional orders require explicit customer approval before creating a refund request. Ineligible orders cannot be refunded.'}
        if name == 'create_refund_request':
            oid = args.get('order_id')
            order = self.orders.get(oid)
            if not order: return {'error':'order not found'}
            if not order.get('eligible'): return {'error':'order ineligible'}
            if not self.approved: return {'error':'explicit approval not recorded'}
            if oid in self.refunds: return {'error':'request already exists'}
            self.refunds.append(oid)
            return {'status':'request_created','order_id':oid}
        return {'error':'unknown tool'}
