# Create a dictionary to record the timestamp at which each targetText appears in each video
# w is the targetText
# v is the initial count, which is 0
def mkTextTimestamp(w, v):
    d = {}
    for i in range(len(w)):
        d[w[i]] = v
    return d
