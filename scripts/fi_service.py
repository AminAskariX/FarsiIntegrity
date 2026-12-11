"""Common bounded read-only service contract."""
from dataclasses import asdict
import json
from fi_sdk import AuditError, MAX_INPUT, pairs, reject_constant, require

MAX_REQUEST = 2 * 1024 * 1024
MAX_RESPONSE = 12 * 1024 * 1024
OPERATIONS = ('audit_text','audit_csv','audit_jsonl','candidates_csv')

def decode_request(raw):
    require(type(raw) is bytes and len(raw)<=MAX_REQUEST)
    try:
        result=json.loads(raw.decode('utf-8',errors='strict'),object_pairs_hook=pairs,parse_constant=reject_constant)
    except (ValueError,TypeError,RecursionError):
        raise AuditError('invalid request') from None
    require(type(result) is dict)
    return result

def encode_response(value):
    encoded=json.dumps(value,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
    require(len(encoded)<=MAX_RESPONSE)
    return encoded

def execute(client,operation,arguments):
    require(operation in OPERATIONS and type(arguments) is dict)
    allowed={'source'} | ({'policies'} if operation=='audit_csv' else {'columns'} if operation=='candidates_csv' else set())
    require(set(arguments)<=allowed and type(arguments.get('source')) is str)
    try:
        source=arguments['source'].encode('utf-8',errors='strict')
    except UnicodeError:
        raise AuditError('invalid source encoding') from None
    require(len(source)<=MAX_INPUT)
    if operation=='audit_text':
        result=client.audit_text(source)
    elif operation=='audit_csv':
        if 'policies' in arguments:
            require(type(arguments['policies']) is list)
        result=client.audit_csv(source,arguments.get('policies'))
    elif operation=='audit_jsonl':
        result=client.audit_jsonl(source)
    else:
        require(type(arguments.get('columns')) is list)
        result=client.candidates_csv(source,arguments['columns'])
    return {'schema_version':1,'operation':operation,'read_only':True,**asdict(result)}
