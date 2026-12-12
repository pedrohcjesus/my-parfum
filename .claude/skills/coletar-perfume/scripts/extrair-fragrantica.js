(() => {
  const texto = document.body.innerText;
  const converter = s => { s = s.trim().replace(',', '.'); return s.toLowerCase().endsWith('k') ? Math.round(parseFloat(s) * 1000) : parseInt(s.replace('.', '')); };
  const secao = (inicio, fim) => { const a = texto.indexOf(inicio); if (a < 0) return ''; const b = texto.indexOf(fim, a + inicio.length); return texto.slice(a + inicio.length, b < 0 ? undefined : b); };
  const pares = (trecho, chaves) => { const saida = {}; const linhas = trecho.split('\n').map(x => x.trim()).filter(Boolean); for (let i = 0; i < linhas.length - 1; i++) { if (chaves.includes(linhas[i]) && /^[\d.,]+k?$/i.test(linhas[i + 1])) saida[linhas[i]] = converter(linhas[i + 1]); } return saida; };
  const ratings = pares(secao('USER RATINGS', 'Perfume rating'), ['love', 'like', 'ok', 'dislike', 'hate', 'winter', 'spring', 'summer', 'fall', 'day', 'night']);
  const longevity = pares(secao('PERFORMANCE', 'SILLAGE'), ['very weak', 'weak', 'moderate', 'long lasting', 'eternal']);
  const sillage = pares(texto.indexOf('SILLAGE') >= 0 ? texto.slice(texto.indexOf('SILLAGE')) : '', ['intimate', 'moderate', 'strong', 'enormous']);
  const gender = pares(secao('GENDER', 'PRICE VALUE'), ['female', 'more female', 'unisex', 'more male', 'male']);
  const value = pares(secao('PRICE VALUE', 'This perfume reminds me'), ['way overpriced', 'overpriced', 'ok', 'good value', 'great value']);
  const nota = texto.match(/Perfume rating\s+([\d.]+)\s+out\s+of\s+5\s+with\s+([\d,.]+k?)\s+votes/i);
  const accords = {};
  document.querySelectorAll('span.truncate').forEach(e => { const p = e.parentElement; if (p && p.style && p.style.width && p.style.background && /%/.test(p.style.width)) accords[e.textContent.trim()] = Math.round(parseFloat(p.style.width) * 10) / 10; });
  const pyramid = secao('PERFUME PYRAMID', 'Vote for ingredients').replace(/\n+/g, ' | ').slice(0, 600);
  const inicioReviews = texto.indexOf('All Reviews By Date');
  const textoReviews = inicioReviews >= 0 ? texto.slice(inicioReviews + 19) : '';
  const fim = textoReviews.search(/\n(Most Popular Positive Reviews|Join Our Fragrance Community)/);
  const corpo = fim >= 0 ? textoReviews.slice(0, fim) : textoReviews;
  const reviewsDoTexto = corpo.split(/\n\s*share\s*\n/).map(b => b.trim()).filter(b => b.length > 0).map(b => {
    const linhas = b.split('\n').map(x => x.trim());
    const reacao = linhas.find(x => /^(love|like|ok|dislike|hate)$/.test(x)) || null;
    const indiceData = linhas.findIndex(x => /^\d\d\/\d\d\/\d\d \d\d:\d\d$/.test(x));
    return { reacao, autor: indiceData > 0 ? linhas[indiceData - 1] : null, data: indiceData >= 0 ? linhas[indiceData] : null, texto: indiceData >= 0 ? linhas.slice(indiceData + 1).join(' ').trim() : linhas.join(' ') };
  }).filter(r => r.data);
  // Aba escondida: o Safari não "desenha" os cartões de review e o innerText vem vazio; lendo a estrutura funciona nos dois casos.
  const limpar = s => (s || '').replace(/\s+/g, ' ').trim();
  let cartoes = [...document.querySelectorAll('#all-reviews [itemprop="review"]')];
  if (!cartoes.length) cartoes = [...new Map([...document.querySelectorAll('[itemprop="review"]')].map(c => [c.id, c])).values()];
  const reviewsDaEstrutura = cartoes.map(c => ({
    reacao: [...c.querySelectorAll('span.rounded-full')].map(s => limpar(s.textContent)).find(x => /^(love|like|ok|dislike|hate)$/.test(x)) || null,
    autor: c.querySelector('meta[itemprop="name"]')?.getAttribute('content') || null,
    data: (c.textContent.match(/\d\d\/\d\d\/\d\d \d\d:\d\d/) || [null])[0],
    texto: limpar(c.querySelector('[itemprop="reviewBody"]')?.textContent)
  })).filter(r => r.data && r.texto);
  const reviews = reviewsDaEstrutura.length ? reviewsDaEstrutura : reviewsDoTexto;
  const prosContras = secao('What People Say', 'Fragram Photos');
  return JSON.stringify({
    titulo: document.title, url: location.href,
    nota: nota ? parseFloat(nota[1]) : null, votos_nota: nota ? converter(nota[2]) : null,
    reviews_total_pagina: (texto.match(/Reviews \(([\d.,]+k?)\)/i) || [])[1] || null,
    ratings, longevity, sillage, gender, value, accords, pyramid,
    pros_contras: prosContras.replace(/\n+/g, ' | ').slice(0, 1500), reviews
  });
})()
