-- Fictional brand: Stride (no real IP)
insert into entities(type,name,attrs) values
('brand','Stride','{"mission":"Everyday running shoes made from recycled materials","values":["honest","energetic","sustainable"]}'),
('product','Stride Flow','{"price_gbp":95,"features":["40% recycled upper","responsive foam midsole","280g"],"use":"daily training"}'),
('product','Stride Trail','{"price_gbp":120,"features":["grippy recycled-rubber outsole","water-resistant upper"],"use":"trail running"}'),
('audience','Urban beginners','{"age":"22-35","motivation":"build a running habit","pain":"overwhelmed by technical jargon"}'),
('tone','Brand voice','{"voice":"warm, direct, encouraging; short sentences; no hype","max_headline_chars":60}'),
('rule','No guarantees','{"kind":"banned_phrase","value":"guaranteed","lang":"en"}'),
('rule','No superlatives','{"kind":"banned_phrase","value":"fastest","lang":"en"}'),
('rule','No medical claims','{"kind":"banned_phrase","value":"injury-proof","lang":"en"}'),
('rule','No guarantees DE','{"kind":"banned_phrase","value":"garantiert","lang":"de"}'),
('rule','Headline length','{"kind":"max_headline_chars","value":60}'),
('market','en-GB','{"language":"British English","currency":"GBP","notes":"understated humour"}'),
('market','de-DE','{"language":"German","currency":"EUR","notes":"formal Sie-form, factual, avoid exaggeration"}')
on conflict (name) do nothing;

-- Tone rules added after first live run (en-GB output used "eco-chic" and "have a gander")
insert into entities(type,name,attrs) values
('rule','No slang: eco-chic','{"kind":"banned_phrase","value":"eco-chic","lang":"en"}'),
('rule','No slang: gander','{"kind":"banned_phrase","value":"gander","lang":"en"}'),
('rule','No hype: game-changer','{"kind":"banned_phrase","value":"game-changer","lang":"en"}'),
('rule','No hype: revolutionary','{"kind":"banned_phrase","value":"revolutionary","lang":"en"}')
on conflict (name) do nothing;
