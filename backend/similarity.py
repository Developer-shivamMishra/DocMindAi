import  numpy as np

def cosine_similarity(a:list[float],b:list[float])-> float:

    x =  np.asarray(a,dtype=float)
    y =  np.asarray(b,dtype=float)

    if x.ndim != 1 or x.shape != y.shape:
        raise ValueError(f"Expected two vectors of equal length")

    scale = np.linalg.norm(x) * np.linalg.norm(y)

    if not np.isfinite(scale) or scale == 0 :
        raise ValueError(f"Vectors must be finite and  nonzero")

    return float(np.dot(x,y) / scale)