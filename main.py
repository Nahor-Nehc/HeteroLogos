import pickle
import os
import time

import numpy as np
import matplotlib.pyplot as plt

from components.Phoneme import Phoneme
from components.PhonemeDistanceMatrix import PhonemeDistanceMatrix
from components.Trie import PhonemeTrie, TrieNode

t = PhonemeTrie.create(os.path.join("data", "cmudict.txt"))
t.pickle("cmudict_trie")

with open(os.path.join("data", "cmudict_trie.pkl"), "rb") as file:
    loaded_data:PhonemeTrie = pickle.load(file)    


N_SHOW = 100

def _display_test_result(l):
    most_residue = 3
    for t, v in l:
        t_ = t
        if isinstance(t[-1], tuple):
            if len(t[-1]) > most_residue:
                t_ = list(t)
                t_[-1] = ", ".join(t[-1][0:most_residue]) + ", ..."
                t_ = tuple(t_)

        print(t_, ":", v)

def display_test_results(tilings, show_all=False):
    if show_all:
        print()
        print("All results")
        for t, v in tilings.items():
            print(t, ":", v)

    print()
    print("Best distances + complexity")
    a = 4
    b = 1
    best = sorted(list(tilings.items()), key=lambda x: x[-1][0]*a + x[-1][1]*b)
    _display_test_result(best[:N_SHOW])
        
    print()
    print("Best complexity")
    best = sorted(list(tilings.items()), key=lambda x: (x[-1][1]))
    _display_test_result(best[:N_SHOW])


    print()
    print("Best distances")
    best = sorted(list(tilings.items()), key=lambda x: (x[-1][0]))
    _display_test_result(best[:N_SHOW])
    

def test1():
    
    t1 = [Phoneme("AH"), Phoneme("B"), Phoneme("EY"), Phoneme("T"), Phoneme("IH"), Phoneme("D")]
    start = time.perf_counter()
    tilings = loaded_data.find_tilings(t1)
    end = time.perf_counter()

    print("Time taken to tile:", end - start)
    
    display_test_results(tilings)

    print(loaded_data.get_all_words(loaded_data.root.children[Phoneme("AH",0)].children[Phoneme("B")].children[Phoneme("EY", 1)].children[Phoneme("T")],False))

def test2():
    t1 = [Phoneme("AH"), Phoneme("B"), Phoneme("EY"), Phoneme("T"), Phoneme("IH"), Phoneme("D"), Phoneme("OW"), Phoneme("V")]
    start = time.perf_counter()
    tilings = loaded_data.find_tilings(t1)
    end = time.perf_counter()

    print("Time taken to tile:", end - start)
    
    display_test_results(tilings)

    # print(loaded_data.get_all_words(loaded_data.root.children[Phoneme("AH",0)].children[Phoneme("B")].children[Phoneme("EY", 1)].children[Phoneme("T")],False))

def test3():
    t1 = [Phoneme("AH"), Phoneme("B"), Phoneme("EY"), Phoneme("T"), Phoneme("IH"), Phoneme("D")]
    ts = np.linspace(10, 10000, 200)
    xs = []
    for t in ts:
        start = time.perf_counter()
        loaded_data.find_tilings(t1)
        end = time.perf_counter()
        
        xs.append(end-start)
    
    plt.plot(ts, xs)
    plt.show()
    
test2()