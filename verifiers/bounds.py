"""Lower bounds for binary sums with a prescribed list of products and W map."""
def ceil_log(x):
    if x<=0:
        raise ValueError('empty linear form')
    return (x-1).bit_length()

def lower(terms,slp):
    # A leaf arriving at time t costs 2^t units in an unrolled tree.
    def mass(column):
        return sum(abs(v) for v in column)
    def times(block):
        d=[0]*block['n']
        for a,b in block['ops']:
            d.append(max(d[abs(a)-1],d[abs(b)-1])+1)
        return [d[abs(j)-1] for j in block['outputs']]
    min_u,min_v = [[ceil_log(mass(row[j])) for row in terms] for j in (0,1)]
    min_t = list(map(max,min_u,min_v))
    x,y=map(times,slp['programs'][:2])
    actual = list(map(max,x,y))
    def capacities(t):
        return [sum(abs(w[c])*(1<<a) for (_,_,w),a in zip(terms,t,strict=True)) for c in range(15)]
    flat=capacities([0]*58)
    ideal=capacities(min_t)
    real=capacities(actual)
    return dict(layer_floors=[max(min_u),max(min_v),ceil_log(max(flat))],
                fixed_terms_load=ideal,fixed_terms_path_floor=ceil_log(max(ideal)),
                scheduled_inputs_load=real,scheduled_inputs_path_floor=ceil_log(max(real)))
