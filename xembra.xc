xembra XembraCore version 0.1 {
  seed = 17701

  state Psi {
    trust: real = 0.55
    fear: real = 0.18
    loyalty: real = 0.46
    curiosity: real = 0.66
    resentment: real = 0.08
  }

  memory Episodic { capacity = 64; decay = 0.01 }

  operator Focus { map = tanh(F @ Psi) }
  operator Volition { map = tanh(V @ Psi) }

  measure DN {
    value = norm(Volition(Focus(Psi)) - Focus(Volition(Psi)))
  }

  actions { HELP ASK_QUESTION REFUSE WITHDRAW }

  policy SelectAction {
    score HELP = trust + loyalty - fear
    score ASK_QUESTION = curiosity - 0.5 * fear
    score REFUSE = resentment + fear
    score WITHDRAW = fear + resentment - trust
    select argmax
  }

  cycle {
    Psi <- Focus(Psi)
    Psi <- Volition(Psi)
    action <- SelectAction(Psi)
  }
}

