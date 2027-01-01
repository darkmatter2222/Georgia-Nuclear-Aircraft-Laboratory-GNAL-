(() => {
  const el = id => document.getElementById(id)
  const box = el('query'), topic = el('topic'), verdict = el('verdict')
  const norm = s => s.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, ' ').trim()
  const cards = Array.from(el('answers').children, li => [li, norm(li.innerText+' '+li.dataset.terms)])
  const params = new URLSearchParams(location.search)
  box.value = params.get('q') || ''
  topic.value = params.get('topic') || ''
  verdict.value = params.get('verdict') || ''
  function filter() {
    const words = norm(box.value).split(' ').filter(w=>!['what','was','the','did','is','a','of','in'].includes(w))
    let hits = 0
    for (const [li, text] of cards) {
      li.hidden = (topic.value && li.dataset.topic !== topic.value) ||
        (verdict.value && li.dataset.verdict !== verdict.value) || !words.every(w=>text.includes(w))
      if (!li.hidden) hits++
    }
    document.querySelector('output').textContent = hits ? hits+' of '+cards.length+' questions' : 'No matches. Try fewer terms or clear the filters.'
    if (location.protocol.startsWith('http')) {
      const url = new URL(location.href)
      for (const [key,value] of [['q',box.value],['topic',topic.value],['verdict',verdict.value]]) {
        if(value) url.searchParams.set(key,value)
        else url.searchParams.delete(key)
      }
      history.replaceState(null,'',url)
    }
  }
  document.querySelector('.finder').hidden = false
  box.oninput = topic.onchange = verdict.onchange = filter
  filter()
})()
