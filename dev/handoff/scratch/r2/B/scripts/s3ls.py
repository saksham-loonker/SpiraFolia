import sys, re, json, urllib.request, urllib.parse, collections
B='https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
D='PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/'
def ls(prefix, delim=None, maxpages=10000):
    q={'list-type':'2','prefix':prefix}
    if delim: q['delimiter']=delim
    keys=[]; pref=[]; n=0
    while True:
        t=urllib.request.urlopen(B+'?'+urllib.parse.urlencode(q),timeout=60).read().decode()
        keys+=[(k,int(s)) for k,s in re.findall(r'<Contents><Key>([^<]*)</Key>.*?<Size>(\d+)</Size>',t)]
        pref+=re.findall(r'<CommonPrefixes><Prefix>([^<]*)</Prefix>',t)
        m=re.search(r'<NextContinuationToken>([^<]*)<',t); n+=1
        if not m or n>=maxpages: return keys,pref,bool(m)
        q['continuation-token']=m[1]
