import json, itertools
W={"C1":25,"C2":20,"C3":20,"C4":15,"C5":10,"C6":10}
S={"A":{"C1":3,"C2":3,"C3":5,"C4":4,"C5":5,"C6":4},
   "B":{"C1":4,"C2":4,"C3":4,"C4":4,"C5":3,"C6":5},
   "C":{"C1":1,"C2":2,"C3":3,"C4":2,"C5":4,"C6":1},
   "D":{"C1":3,"C2":2,"C3":3,"C4":2,"C5":2,"C6":3}}
def tot(w,s): return round(sum(w[c]*s[c] for c in w)/5,1)
res={"base":{a:tot(W,S[a]) for a in S}}
# sensitivity: move 10 points from one criterion to another (all pairs), report winners
sens=[]
for src,dst in itertools.permutations(W,2):
    w=dict(W); d=min(10,w[src]); w[src]-=d; w[dst]+=d
    t={a:tot(w,S[a]) for a in S}; win=max(t,key=t.get)
    sens.append((src,dst,t["A"],t["B"],win))
res["pair_shifts"]=sens
res["winners"]={k:sum(1 for x in sens if x[4]==k) for k in S}
# confirmed React/TS fluency scenario
SA=dict(S["A"]); SA["C1"]=4; SA["C2"]=4
res["A_if_fe_confirmed"]=tot(W,SA)
# break-even: how much weight on C3+C5 needed for A to beat B at base scores
res["A_minus_B_base"]=round(res["base"]["A"]-res["base"]["B"],1)
# equal weights
EQ={c:100/6 for c in W}; res["equal_weights"]={a:round(sum(EQ[c]*S[a][c] for c in W)/5,1) for a in S}
# no schedule weight emphasis: C1 at 15
w=dict(W); w["C1"]=15; w["C3"]=30; res["C1_15_C3_30"]={a:tot(w,S[a]) for a in S}
json.dump(res,open('gen/matrix.json','w'),indent=1)
print(json.dumps({k:v for k,v in res.items() if k!='pair_shifts'},indent=1))
for x in sens: print(x)
