// Readable translation of simple inline notation only. Preserve complex expressions verbatim.
export function readable(value) {
  const symbols = {
    alpha: 'α',
    beta: 'β',
    gamma: 'γ',
    delta: 'δ',
    theta: 'θ',
    pi: 'π',
    sigma: 'σ',
    lambda: 'λ',
    mu: 'μ',
    times: '×',
    cdot: '·',
    leq: '≤',
    geq: '≥',
    approx: '≈',
    pm: '±',
    infty: '∞',
    rightarrow: '→',
  }
  return value.replace(/\$([^$\n]{1,300})\$/g, (original, formula) => {
    if (/^\d+(?:[.,]\d+)?\s/.test(formula)) return original
    const clean = formula
      .replace(/\\([a-zA-Z]+)/g, (raw, name) =>
        Object.hasOwn(symbols, name) ? symbols[name] : raw,
      )
      .replace(/\^(?:\{([23])\}|([23])(?!\d))/g, (_, braced, short) =>
        (braced || short) === '2' ? '²' : '³',
      )
    return /[\\{}]/.test(clean) ? original : clean
  })
}
