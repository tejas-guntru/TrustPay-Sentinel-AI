"""Bounded, internal-only graph, event and account simulations."""
from collections import Counter
from math import log1p
import networkx as nx
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler
from .familiarity import isolation, compare


def graph_analysis(edges,merchant=False):
    if not edges:
        return None,None,dict(missing="graph")
    if len(edges)>600:
        raise ValueError("Graph limit")
    graph=nx.DiGraph()
    devices={}
    for a,b,amount,minute,device in edges:
        info=graph.get_edge_data(a,b,default={})
        graph.add_edge(a,b,weight=info.get("weight",0)+1,total=info.get("total",0)+amount)
        if device:
            devices.setdefault(device,set()).add(a)
    if len(graph)>610:
        raise ValueError("Node limit")
    g=graph.to_undirected()
    groups=nx.community.louvain_communities(g,seed=42)
    largest=max(d for _,d in graph.in_degree())
    outgoing=max(d for _,d in graph.out_degree())
    repeated=max(d["weight"] for _,_,d in graph.edges(data=True))
    elapsed=max(x[3] for x in edges)-min(x[3] for x in edges)
    devices=max(map(len,devices.values()),default=0)
    bridge=list(nx.articulation_points(g))
    cycles=any(len(c)>=3 for c in nx.strongly_connected_components(graph))
    chain=any(3 in nx.single_source_shortest_path_length(graph,v,cutoff=3).values() for v in graph)
    if devices>=3: label="SHARED_DEVICE_RING"
    elif largest>=15: label="MERCHANT_HUB" if merchant else "COLLECTOR"
    elif repeated>=8 and elapsed<=60: label="BURST"
    elif cycles and len(bridge)>0: label="BRIDGE"
    elif chain and elapsed<=5: label="CHAIN"
    elif cycles and len(graph)<=4 and elapsed<=10: label="CYCLE"
    elif len(edges)==1 and edges[0][2]>=5000000: label="SINGLE_LARGE_EDGE"
    elif len(graph)>2: label="COMMUNITY"
    else: label="PAIR"
    return label,15 if label in ("PAIR","MERCHANT_HUB","COMMUNITY") else 73,dict(
        fan_in=largest,fan_out=outgoing,max_edge_weight=repeated,communities=len(groups),
        bridges=len(bridge),cycles=cycles,bounded_chain=chain,shared_device_count=devices,span_minutes=elapsed)


def cluster(points):
    # amount in paise, hour, frequency, new recipient, collect, keyword, rejection, merchant
    if not 4<=len(points)<=128:
        return None,None,dict(missing="activity_batch")
    matrix=StandardScaler().fit_transform([[log1p(row[0]),*row[1:]] for row in points])
    labels=DBSCAN(eps=1.5,min_samples=3,algorithm="kd_tree",n_jobs=1).fit_predict(matrix)
    group=int(labels[-1])
    members=[x for x,c in zip(points,labels) if c==group]
    amount,hour,freq,new,collect,keyword,reject,merchant=points[-1]
    if group==-1: label="NOISE"
    elif keyword: label="KEYWORD_CLUSTER"
    elif reject>=3 or freq>=10 or (hour<5 and new and amount>=500000): label="SUSPICIOUS_CLUSTER"
    else: label="NORMAL_CLUSTER"
    return label,{"NOISE":35,"SUSPICIOUS_CLUSTER":70,"KEYWORD_CLUSTER":60,"NORMAL_CLUSTER":12}[label],dict(
        cluster_id=group,noise=group==-1,members=len(members),mean_frequency=sum(r[2] for r in members)/len(members))


def outlier(kind,rows,current):
    if not current or not rows:
        return None,None,dict(missing="historical_observations")
    if len(rows)>128 or len(current)>12:
        raise ValueError("Observation limit")
    stats=isolation(rows,current)
    if not stats:
        return None,None,dict(missing="minimum_eight_observations")
    if kind=="behavior":
        amount,hour,freq,new,device,location,category,cancel,direction=current
        stats.update(compare(amount,[r[0] for r in rows]))
        # Suppress isolated moderate deviations without another behavioural change.
        triggers=[stats.get("spike") and stats.get("amount_ratio",0)>=8,hour<5 and amount>=1000000,freq>=8,device,location,category,cancel>=4,direction]
    elif kind=="account":
        inbound,unique,forwarded,dormancy,repeats,rejections,night,notes,outbound=current
        triggers=[inbound>10,unique>.9 and inbound>=10,forwarded>.85,dormancy>=60 and inbound>=10,
                  repeats>=8,rejections>.65,night>.85,notes>=10,outbound>=20]
    else:
        count,repeat,rise,qr,override,gap,language,night,campaign=current
        triggers=[count>=10,repeat>=5,rise>=50,qr>=5,override>=3,gap<=1 and count>=4,language,night>=3,campaign>=10]
    votes=sum(bool(flag) for flag in triggers)
    abnormal=votes>=2 or (votes and stats["outlier"])
    if kind=="account" and inbound>=3 and night>=.95 and max(row[6] for row in rows)<.5:
        abnormal=True
        stats["new_night_only_pattern"]=True
    return ("ANOMALY" if abnormal else "NORMAL"),(75 if abnormal else 18),dict(stats,signals=votes)


def operational(latency_ms,baseline_ms):
    return "SYSTEM_ANOMALY" if latency_ms>max(1000,baseline_ms*4) else "NORMAL"
