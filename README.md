# HeteroLogos

HeteroLogos is a writing tool built specifically to aid in writing heterologous sentences.

## Definition of heterologos

Clarification: Hetero***logos*** is a noun, while hetero***logous*** is an adjective.

Heterologos is an extension of the idea of the historical linguistic [rebracketing](https://en.wikipedia.org/wiki/Rebracketing'), which is a process where a word originally derived from one set of morphemes is broken down or bracketed into a different set.

A heterologous phrase is a series of syllables which can be 'rebracketed' in two different ways into two distinct sentences of normal words. An example of a heterologous phrase would be: war terminates <=> water minutes.

We define strong heterologos to be where the syllables are exactly the same in both rebracketing apart from maybe stress, whereas a weak heterologos allows for some deviation in syllables such as: win terrible <=> winter bible.

In addition we also define simple heterologos to be when we use identical words (or segments of compound words) to ensure heterology such as: **war** pharaohs <=> **war**fare arose. Complex heterologos does not rely on using the same words such as the first two examples. Simple heterologos is likely to occur especially when using short necessary words such as articles or common verbs but complex heterologos is usually more desirable for aesthetic reasons because it is harder to achieve manually.


## Overview

The tools aims to aid but not solve the challenge of writing heterologically with three steps:
- IPA lookup
- LLM scoring
- Syntax analysis

The user will be shown two sections, one above the other. When they start typing, the section which is shorter will automatically suggest words that are heterologos to the overlapping longer section. We call this section between the ends of the two sections the 'overhang'.

The suggestions should be as strong and complex as possible but should weaken the constraints as fewer words fit the criteria. The user should still be able to edit the strength and complexity manually as well. The suggestions should also try to follow general linguistic syntax rules such as subject-verb-object ordering, and adjective-noun ordering.

### IPA lookup

The tool will attempt to find the [ARPABET](https://en.wikipedia.org/wiki/ARPABET) phonemes of every word inputted by querying a [local copy](https://raw.githubusercontent.com/cmusphinx/cmudict/refs/heads/master/cmudict.dict) of the [CMUdict](http://www.speech.cs.cmu.edu/cgi-bin/cmudict). If no result is found one will be attempted to be generated using [phonemizer](https://bootphon.github.io/phonemizer/), converted into the same symbols as CMUdict, then added to an additional file which will be used in conjunction with the CMUdict.

The second step is to search for all words which could populate the overhang. This step will be the most complex and computationally intense step (unless using local LLM). We could naively look at every possible word break location in the overhang, but since our main goal is simply predicting the next word, we can just look for the next word, trying to fit as much of the overhang as possible. This approach would populate results faster but comes at the disadvantage of not being able to pass phrases that could fit the overhang to the LLM scoring system. Instead we could procedurally populate the suggestion:
- Find all next possible single words (fast-ish as only n comparisons needed)
- (reorder suggestions with LLM scoring here?)
- For each possible word, recursively check for next possible word of the new overhang
- (store a tuple in a dictionary (word length, word location in overhang, word) which reduces repeat checks)

### Syntax analysis

Our result should be grammatically sensible which means following syntactic rules such as verb conjugation, noun declension, etc.
However it would require categorising each word in the dictionary and potentially manually inputting syntax rules which would be time consuming.

### LLM prediction

In order to refine the suggestions made, an open-weight (ideally local) LLM can be used to score each suggestion made by the brute force IPA lookup.
Theoretically we may not need a frontier model because we are not interested in the direct output the model is able to provide. At a minimum, we need a model that 'understands' that adjectives come before nouns, and subjects come before verbs and objects to provide our syntax analysis.

## Design

### IPA lookup

(Need)
We want to find the phonemes of every word.
Decide whether we want to search the dictionary every time a character is entered or to wait until the end of the word has been typed.
If the word is not recognised by the CMUdict then we need to use phonemizer to guess the pronounciation.
We need a way for the user to correct the pronounciation though in case it is incorrect.
The phonemizer should not be used unless the word is finished (space is pressed).


(Want)
We should consider if the word has multiple possible pronounciations. If it does, we need to be able to hold both pronounciations in memory, and when looking up the possible next word calculate the branches on both trees. Alternatively if this is too time intensive we could ask the user which pronounciation they want to use.

(Cosmetic)
We will try and link the two sequences of phonemes together using tags such as \[i\]gnore, \[o\]verhang, and \[f\]orce match.
During linking, we will just go through the phonemes one at a time and link them together. If a phoneme is marked ignore, we skip it entirely. If it is marked force match, we force them to link. We can then calculate the entire distance for the linked phonemes between each force match, and then possibly remove/add ignore tags to minimise the distance.

ALTERNATIVE
use Kondrak's alignment program

### Trie

In order to efficiently look up matches to an overhang, a Trie structure will be used. It results in a search time complexity of $O(n)$ and is faster than hashing as there is no need to compute a hash. (?verify?)

#### Nodes

(Need)
Each node will contain a Phoneme (containing the string and the stress) and a list of all words which terminate at that phoneme. We do not want to create separate child nodes for each stress because it makes it easier to calculate strength of a suggestion (see later).

We delegate finding the distance to the Phoneme.

#### Phoneme

(Need)
Contains the ARPABET string representation and the stress given by CMUdict
0 - unstressed
1 - primary stress
2 - secondary stress

The difference in stress is not too important but can improve the strength of the heterology. The difference between stressed and unstressed to primary and secondary stress is larger (and prioritised).

It contains the method used for finding the distance between two phonemes.

We use the `aline` function at the `nltk` python library (using a conversion between ARPABET and IPA used by `nltk`) to generate a phoneme distance matrix which is used to looked up the distances between two phonemes.

#### Search (depth first)

(Need)
The inputs are the trie and the list of phonemes to match.
Once the end of the overhang is hit by the search, we can just output every word left in the subtrie

We start a recursive search where each recursive state contains the following information:
- position: current input phoneme index
- current node: current trie position
- current sentence: words found so far
- word added: whether a word ended recently
- current distance: accumulated phoneme distance
- current complexity: accumulated phoneme complexity
- results: dictionary mapping word tuples ("sentences") to (distance, complexity)

We compare the current input phoneme with every child phoneme of the current node using the Phoneme's distance method.

We then only proceed down to the children which meet a distance per word threshold in order to cut down the search space. The fewer children we proceed with yields increased strength as only the most closely fitting phonemes will continue. But also leads to reduced complexity as small single phoneme words will have 0 distance.
We also have a complexity per word threshold that we do not want to exceed to prevent a simple chain of one/two letter words.

If the child node contains words, we can add that word to the current sentence, then recursively search for matches for the next input phoneme -- passing on an updated distance and complexity as well, and setting the next trie node to search to be the root.

We then explore the same child (supposing it does not end on a word), recursively searching for a match for the next input phoneme but setting the next trie node to search to be the child.

Once we reach the end of the graph, we add the accumulated sentence to the results.

We use recursion implicitly, storing recursion states in a heap (ordered by a weighted sum of complexity distance and distance). This allows us to search through most promising states first and also to discard the most costly states when we hit a certain max_heap_size.

#### Search Pruning

We need a way to cut down the search space because the CMUdict contains a vast quantity of possible words.

In order to do this, it could be useful to consider some concrete examples of what makes certain words feel closer in sound to others:
- if the entire sequence consists of close, but not exactly the same phonemes vs if the entire sequence is the same apart from one large deviation?
- we 


# Notes for me

Decrease the constants for longer phoneme sequence
Refactor to use heaps?
Dynamically change thresholds and max children on the fly to cull more branches?
Maintain a certain size stack by removing bad performing branches?

we need to check that the input words are not in the tiled results so pass in the word at tiling initiation? but how to know which bit of the word corresponds? phonemize each word individually so we can input the list of words at the top to check the output doesnt include it?
remember to strip the words in tiling word.strip("()1234567890 ") to remove pronounciation markings

Is there a way to map complexity and distance to a mroe comprehensible metric? saying this heterlogous sentence has complexity 43 doesnt make a lot of sense intuitively? would influence a redesign of the complexity scoring system to match the intuition

