"""Restricted MCP stdio preview targeting protocol revision 2025-11-25."""
import argparse
import sys
from fi_sdk import Client, AuditError, KINDS, MAX_INPUT
from fi_service import OPERATIONS, MAX_REQUEST, decode_request, encode_response, execute

PROTOCOL='2025-11-25'

def tools():
    descriptions={
        'audit_text':'Audit explicit UTF-8 text for Persian Unicode issues.',
        'audit_csv':'Audit headerless CSV using optional positional policies.',
        'audit_jsonl':'Audit JSON Lines keys and string values.',
        'candidates_csv':'Find exact normalized candidate groups for human review; never merge.'}
    result=[]
    for name in OPERATIONS:
        properties={'source':{'type':'string','maxLength':MAX_INPUT,'description':'Explicit authorized source text, not a file path; at most 1 MiB UTF-8.'}}
        required=['source']
        if name=='audit_csv':
            properties['policies']={'type':'array','minItems':1,'maxItems':1024,'items':{'type':'string','enum':sorted(KINDS|{k+'?' for k in KINDS})}}
        if name=='candidates_csv':
            properties['columns']={'type':'array','minItems':1,'maxItems':8,'uniqueItems':True,'items':{'type':'integer','minimum':1,'maximum':1024}}
            required.append('columns')
        result.append({'name':name,'description':descriptions[name]+' Local engine only; obtain user authorization before sending sensitive data.',
                       'inputSchema':{'type':'object','properties':properties,'required':required,'additionalProperties':False},
                       'annotations':{'readOnlyHint':True,'destructiveHint':False,'openWorldHint':False}})
    return result

def error(identifier,code,message):
    return {'jsonrpc':'2.0','id':identifier,'error':{'code':code,'message':message}}

def success(identifier,result):
    return {'jsonrpc':'2.0','id':identifier,'result':result}

class Session:
    def __init__(self,client):
        self.client=client
        self.state='new'

    def handle(self,msg):
        if type(msg) is not dict:
            return error(None,-32600,'Invalid request')
        has_id='id' in msg
        identifier=msg.get('id')
        valid_id=(type(identifier) is int and abs(identifier)<=9007199254740991) or (type(identifier) is str and 0<len(identifier)<=128)
        if (msg.get('jsonrpc')!='2.0' or type(msg.get('method')) is not str or
                set(msg)-{'jsonrpc','id','method','params'} or (has_id and not valid_id)):
            return error(None,-32600,'Invalid request')
        method=msg['method']
        params=msg.get('params',{})
        if not has_id:
            if method=='notifications/initialized' and self.state=='negotiated' and type(params) is dict:
                self.state='ready'
            return None
        if type(params) is not dict:
            return error(identifier,-32602,'Invalid params')
        if method=='ping':
            return success(identifier,{})
        if method=='initialize':
            if self.state!='new' or type(params.get('protocolVersion')) is not str or type(params.get('capabilities')) is not dict or type(params.get('clientInfo')) is not dict or not all(type(params['clientInfo'].get(k)) is str for k in ('name','version')):
                return error(identifier,-32602,'Invalid initialization')
            self.state='negotiated'
            return success(identifier,{'protocolVersion':PROTOCOL,'capabilities':{'tools':{'listChanged':False}},'serverInfo':{'name':'FarsiIntegrity','version':'0.1.0-preview'},'instructions':'Read-only local audit. Do not submit private data without user authorization. Candidate groups are not merge instructions.'})
        if self.state!='ready':
            return error(identifier,-32000,'Initialization required')
        if method=='tools/list':
            if params.keys()-{'_meta'}:
                return error(identifier,-32602,'Invalid params')
            return success(identifier,{'tools':tools()})
        if method=='tools/call':
            name=params.get('name')
            args=params.get('arguments',{})
            if type(name) is not str or name not in OPERATIONS or params.keys()-{'name','arguments','_meta'}:
                return error(identifier,-32602,'Unknown tool or invalid params')
            try:
                result=execute(self.client,name,args)
                response=success(identifier,{'content':[{'type':'text','text':encode_response(result).decode('ascii')}],'isError':False})
                encode_response(response)
                return response
            except AuditError:
                return success(identifier,{'content':[{'type':'text','text':'Audit rejected; discard result.'}],'isError':True})
        return error(identifier,-32601,'Method not found')

def serve(client,stdin,stdout):
    session=Session(client)
    while True:
        line=stdin.readline(MAX_REQUEST+2)
        if not line:return 0
        if len(line)>MAX_REQUEST+1 or not line.endswith(b'\n'):
            stdout.write(encode_response(error(None,-32600,'Request too large or incomplete'))+b'\n')
            stdout.flush()
            return 2
        try:
            msg=decode_request(line[:-1])
        except AuditError:
            response=error(None,-32700,'Parse error or invalid message')
        else:
            response=session.handle(msg)
        if response is not None:
            stdout.write(encode_response(response)+b'\n')
            stdout.flush()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',required=True)
    args=parser.parse_args()
    try:
        return serve(Client(args.binary),sys.stdin.buffer,sys.stdout.buffer)
    except (AuditError,OSError,ValueError):
        print('MCP service rejected',file=sys.stderr)
        return 2

if __name__=='__main__':sys.exit(main())
