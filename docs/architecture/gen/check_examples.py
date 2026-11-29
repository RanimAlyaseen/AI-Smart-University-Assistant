import yaml, sys
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
spec=yaml.safe_load(open(sys.argv[1]))
reg=Registry().with_resource("urn:spec", Resource.from_contents(spec, default_specification=DRAFT202012))
bad=0;n=0
def check(schema, inst, where):
    global bad,n; n+=1
    s=yaml.safe_load(yaml.dump(schema).replace("'#/components","'urn:spec#/components"))
    errs=list(Draft202012Validator(s, registry=reg, format_checker=Draft202012Validator.FORMAT_CHECKER).iter_errors(inst))
    if errs: bad+=1; print("ERR", where, [e.message[:160] for e in errs[:3]])
for p,ops in spec['paths'].items():
    for m,o in ops.items():
        rb=o.get('requestBody',{}).get('content',{}).get('application/json')
        if rb and 'example' in rb: check(rb['schema'], rb['example'], f'{m} {p} request')
        for code,r in o['responses'].items():
            c=r.get('content',{}).get('application/json') if isinstance(r,dict) else None
            if not c: continue
            if 'example' in c: check(c['schema'],c['example'],f'{m} {p} {code}')
            for k,v in c.get('examples',{}).items(): check(c['schema'],v['value'],f'{m} {p} {code} {k}')
for k,r in spec['components']['responses'].items():
    check({"$ref":"#/components/schemas/Problem"}, r['content']['application/problem+json']['example'], 'problem '+k)
print('checked',n,'failed',bad)
sys.exit(1 if bad else 0)
