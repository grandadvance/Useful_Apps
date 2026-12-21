# Градиентный спуск - база любой нейронки

На каждом шаге веса модели нейронной сети обновляются в направлении, противоположном градиенту функции потерь:

\[w_{t+1} = w_t - \eta \nabla L(w_t)\]

PS: ну круто же! :))

---

## Пример реализации на Python


```python
def gradient_step(w: float, grad: float, lr: float = 0.01) -> float:
    return w - lr * grad
```

---


## Brainsburg
