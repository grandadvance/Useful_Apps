# Gradient Descent

At each step, model weights are updated opposite to the loss gradient:

\[w_{t+1} = w_t - \eta \nabla L(w_t)\]

---

## Python Implementation

```python
def gradient_step(w: float, grad: float, lr: float = 0.01) -> float:
    return w - lr * grad
```
