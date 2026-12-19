"""Owner-scoped relationship and transaction pattern observations."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
from statistics import median
from unicodedata import normalize
import networkx as nx
from sklearn.ensemble import IsolationForest
from .training import infer

WEIGHTS=dict(success=.25,frequency=.20,recency=.15,amount=.15,direction=.15,graph=.10)
FAMILIAR, PARTIAL = 75,40
MIN_HISTORY=8
SYNTHETIC_TEMPLATE="Authorise a debit to collect your contest winnings from the demo desk."


def digest(text):
    return sha256(" ".join(normalize("NFC",text).casefold().split()).encode()).hexdigest()


TEMPLATES={digest(SYNTHETIC_TEMPLATE):"synthetic-v1-contest"}


def compare(amount, amounts):
    if not amounts or not amount:
        return {}
    center=median(amounts)
    mad=median(abs(x-center) for x in amounts)
    ratio=amount/center if center else None
    return dict(median_minor=center,mad=mad,amount_ratio=ratio,deviation=amount-center,
                spike=bool(ratio and ratio>=4 and amount-center>5*mad))


def isolation(rows, point):
    if len(rows)<MIN_HISTORY:
        return {}
    forest=IsolationForest(n_estimators=40,random_state=42,n_jobs=1,contamination="auto")
    forest.fit(rows)
    score=float(forest.decision_function([point])[0])
    return dict(anomaly_score=round(score,5),outlier=score<0)


def relationship_graph(sender, events, now):
    graph=nx.DiGraph()
    for event in events:
        a,b=(event.recipient,sender) if event.action=="receive" else (sender,event.recipient)
        info=graph.get_edge_data(a,b,default={})
        graph.add_edge(a,b,weight=info.get("weight",0)+1,
            successful=info.get("successful",0)+int(event.successful is True),
            total=info.get("total",0)+event.amount_minor_units,last=event.when,
            age=info.get("age",(now-event.when).total_seconds()/86400),direction=event.action)
    return graph


def familiarity(f,ctx):
    text=f.get("normalized_text","")
    template=TEMPLATES.get(digest(text))
    if template:
        return "KNOWN_SCAM_PATTERN",95,dict(template=template,pattern_status="KNOWN_SCAM_PATTERN",
            explanation="Exact normalized match to a synthetic template.")
    recipient=f.get("recipient_identifier")
    if not recipient or ctx.history is None and not ctx.verified_empty:
        return None,None,dict(missing="authorized_history_or_recipient",
                              explanation="Recipient or authorized history unavailable.")
    if not ctx.sender or not f.get("captured_at"):
        return None,None,dict(missing="sender_or_time")
    now=datetime.fromisoformat(f["captured_at"])
    events=ctx.history.events if ctx.history else []
    if any(e.when>=now for e in events):
        return None,None,dict(missing="strictly_prior_history")
    # Collapse exact duplicate records. Different authorized records remain distinct.
    events=list({e.model_dump_json():e for e in events}.values())
    history=[e for e in events if e.recipient==recipient]
    n=len(history)
    graph=relationship_graph(ctx.sender,events,now)
    undirected=graph.to_undirected()
    undirected.add_nodes_from([ctx.sender,recipient])
    edge=undirected.get_edge_data(ctx.sender,recipient)
    successes=sum(e.successful is True for e in history)
    success_known=all(e.successful is not None for e in history)
    days=(now-history[-1].when).total_seconds()/86400 if n else None
    age=(now-history[0].when).total_seconds()/86400 if n else None
    amount=f.get("amount_minor_units")
    stats=compare(amount,[e.amount_minor_units for e in history])
    action=f.get("requested_action")
    actions=[e.action for e in history if e.action and e.action!="unknown"]
    consistency=(actions.count(action)/len(actions) if action and action!="unknown" and actions else None)
    gaps=[(b.when-a.when).total_seconds()/86400 for a,b in zip(history,history[1:])]
    period=median(gaps) if gaps else None
    recurrence="weekly" if period and 6<=period<=8 else "monthly" if period and 27<=period<=32 else "irregular"
    recent=sum((now-e.when).total_seconds()<=3600 for e in history)
    hour=now.hour
    unusual_time=bool(n>=3 and all(4<abs(hour-e.when.hour)<20 for e in history))
    strength=min(1,n/5)
    parts=dict(frequency=min(n/5,1),graph=strength)
    if n:
        parts["recency"]=max(0,1-days/180)
        if success_known:
            parts["success"]=successes/n
        if "amount_ratio" in stats:
            parts["amount"]=min(stats["amount_ratio"],1/stats["amount_ratio"])
        if consistency is not None:
            parts["direction"]=consistency
    coverage=sum(WEIGHTS[k] for k in parts)
    index=round(100*sum(WEIGHTS[k]*v for k,v in parts.items())/coverage,2)
    relation="FAMILIAR" if index>=FAMILIAR else "PARTIALLY_FAMILIAR" if index>=PARTIAL else "UNFAMILIAR"
    predicted,prob=infer("relationship",[n,successes if success_known else -1,days if n else -1,age if n else -1])
    if not n:
        relation="UNFAMILIAR"
    elif days>180 or not success_known or not successes:
        relation="PARTIALLY_FAMILIAR" if successes or not success_known else "UNFAMILIAR"
    elif recent and consistency==1 and stats.get("amount_ratio")==1 and history[-1].successful:
        relation="FAMILIAR"
    elif predicted=="FAMILIAR" and successes>=3 and days<=60:
        relation=predicted
    if n>=MIN_HISTORY and amount:
        stats.update(isolation([[e.amount_minor_units,e.when.hour,int(e.action=="approve_collect")] for e in history],
                               [amount,hour,int(action=="approve_collect")]))
    flags=[]
    if n and stats.get("spike"):
        flags.append("amount spike")
    if n and consistency==0:
        flags.append("direction change")
    if n and (ctx.device_changed or ctx.location_changed or unusual_time):
        flags.append("context change")
    if n and stats.get("outlier") and abs(stats.get("amount_ratio",1)-1)>.5:
        flags.append("statistical outlier")
    if f.get("intent")=="receive" and action in ("send","approve_collect"):
        flags.append("receive versus debit")
    pattern="UNFAMILIAR_PATTERN" if flags else "NO_OBSERVED_CHANGE"
    label=pattern if flags else relation
    explanation=f"{n} prior interactions. "
    if stats.get("spike"):
        explanation+=f"Amount is {stats['amount_ratio']:.2f} times the previous median. "
    explanation+=", ".join(flags) or ("Dormant relationship." if days and days>180 else relation.replace("_"," ").title())
    return label,{"FAMILIAR":10,"PARTIALLY_FAMILIAR":35,"UNFAMILIAR":45,
        "UNFAMILIAR_PATTERN":80}[label],dict(relationship_status=relation,pattern_status=pattern,
        forest_class=predicted,uncalibrated_probability=prob,familiarity_index=index,coverage=round(coverage,3),
        prior_count=n,successes=successes if success_known else None,success_ratio=parts.get("success"),
        days_since_last=days,relationship_days=age,direction_consistency=consistency,
        unusual_time=unusual_time if n>=3 else None,recurrence=recurrence,recent=recent,
        counterparties=undirected.degree(ctx.sender),direct_edge=bool(edge),edge_weight=n,graph_strength=strength,degree=undirected.degree(recipient),
        common_neighbors=len(list(nx.common_neighbors(undirected,ctx.sender,recipient))),
        components=nx.number_connected_components(undirected),explanation=explanation,
        device_changed=ctx.device_changed,location_changed=ctx.location_changed,**stats)
