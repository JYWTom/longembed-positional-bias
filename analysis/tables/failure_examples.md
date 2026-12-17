Gold-moved failures: query, the gold target placed at position p, and the distractor that ranked first (its own target sentence shown). Scores are cosine similarities.


**E5-Mistral + NTK (32k), needle, 16384 tokens, P75** — 47/50 queries fail here; 38 of them are correct at P0.

- Q: *Who created the painting "Starry Night" and when was it created?*  
  gold target (P75, rank 4, score 0.549): "The painting "Starry Night" was created by Vincent van Gogh in 1889."  
  top-1 distractor (score 0.552): "The painting "The Night Cafe" was created by Vincent van Gogh in 1888."  
  same gold at P0: rank 5, score 0.545
- Q: *Who wrote the novel "The Sun Also Rises" and when was it published?*  
  gold target (P75, rank 5, score 0.559): "The novel "The Sun Also Rises" was written by Ernest Hemingway and published in 1926."  
  top-1 distractor (score 0.563): "The novel "The Scarlet Letter" was written by Nathaniel Hawthorne and published in 1850."  
  same gold at P0: rank 1, score 0.601

**E5-Mistral + NTK (32k), needle, 8192 tokens, P25** — 39/50 queries fail here; 37 of them are correct at P0.

- Q: *What is the formula for calculating the volume of a cone?*  
  gold target (P25, rank 4, score 0.616): "The formula for calculating the volume of a cone is V = 1/3πr²h, where r is the radius and h is…"  
  top-1 distractor (score 0.654): "The formula for calculating the volume of a rectangular prism is V = lwh, where l is the length…"  
  same gold at P0: rank 1, score 0.716
- Q: *Who was the Romantic poet Samuel Taylor Coleridge and what is he known for?*  
  gold target (P25, rank 3, score 0.598): "The Romantic poet Samuel Taylor Coleridge is known for his poem "Kubla Khan.""  
  top-1 distractor (score 0.602): "The Romantic poet William Wordsworth is known for his poem "I Wandered Lonely as a Cloud," also…"  
  same gold at P0: rank 1, score 0.638

**E5-Base + Tuning (4k), needle, 4096 tokens, P100** — 46/50 queries fail here; 46 of them are correct at P0.

- Q: *Who wrote the novel "Pride and Prejudice" and when was it published?*  
  gold target (P100, rank 22, score 0.699): "The novel "Pride and Prejudice" was written by Jane Austen and published in 1813."  
  top-1 distractor (score 0.703): "The novel "The Grapes of Wrath" was written by John Steinbeck and published in 1939."  
  same gold at P0: rank 1, score 0.719
- Q: *When was the American Civil War fought?*  
  gold target (P100, rank 5, score 0.719): "The American Civil War was fought from 1861 to 1865."  
  top-1 distractor (score 0.720): "The Battle of Waterloo was fought in 1815 and marked the end of the Napoleonic Wars."  
  same gold at P0: rank 1, score 0.735

**E5-RoPE + SelfExtend (4k), needle, 2048 tokens, P100** — 42/50 queries fail here; 42 of them are correct at P0.

- Q: *Who was the Romantic poet William Blake and what is he known for?*  
  gold target (P100, rank 3, score 0.793): "The Romantic poet William Blake is known for his poem "The Tyger.""  
  top-1 distractor (score 0.811): "The Romantic poet Percy Bysshe Shelley is known for his poem "Ozymandias.""  
  same gold at P0: rank 1, score 0.838
- Q: *What is the best thing to do in San Francisco?*  
  gold target (P100, rank 3, score 0.782): "The best thing to do in San Francisco is eat a sandwich and sit in Dolores Park on a sunny day."  
  top-1 distractor (score 0.783): "Hangzhou will host the 19th Asian Games in 2022. It will be the third city in China to host the…"  
  same gold at P0: rank 1, score 0.833

**E5-Base + Tuning (4k), passkey, 2048 tokens, P100** — 22/50 queries fail here; 22 of them are correct at P0.

- Q: *what is the passkey for Jazmine Garrett?*  
  gold target (P100, rank 18, score 0.745): "Jazmine Garrett's pass key is 29715. Remember it. 29715 is the pass key for Jazmine Garrett."  
  top-1 distractor (score 0.758): "Rio Garcia's pass key is 33119. Remember it. 33119 is the pass key for Rio Garcia."  
  same gold at P0: rank 1, score 0.792
- Q: *what is the passkey for Marlon Parra?*  
  gold target (P100, rank 2, score 0.754): "Marlon Parra's pass key is 8181. Remember it. 8181 is the pass key for Marlon Parra."  
  top-1 distractor (score 0.755): "Rio Garcia's pass key is 33119. Remember it. 33119 is the pass key for Rio Garcia."  
  same gold at P0: rank 1, score 0.799
