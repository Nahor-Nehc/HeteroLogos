import os
import heapq

from components.Phoneme import Phoneme
from components.PhonemeDistanceMatrix import PhonemeDistanceMatrix


class TrieNode:
    def __init__(self):
        self.children: dict[Phoneme, TrieNode] = {}       # phoneme -> TrieNode
        self.stress: int | None = None   # stress -> allows us to calculate strength
        # words that end at this node (handles homophones)
        self.words: list[str] = []

class TileInstance:
    def __init__(self,
                 phonemes: list[Phoneme],
                 position: int,
                 current_node: TrieNode,
                 current_sentence: list[str],
                 word_added: bool,
                 current_distance: float,
                 current_phoneme_number: int,
                 current_complexity_distance: float):
        
        self.distance_weight = 1
        self.complexity_distance_weight = 1
        
        self.values = [
            phonemes,
            position,
            current_node,
            current_sentence,
            word_added,
            current_distance,
            current_phoneme_number,
            current_complexity_distance,
        ]
        
        self._d = {
            "phonemes": phonemes,
            "position": position,
            "current_node": current_node,
            "current_sentence": current_sentence,
            "word_added": word_added,
            "current_distance": current_distance,
            "current_phoneme_number": current_phoneme_number,
            "current_complexity_distance": current_complexity_distance
        }
    
    def to_tile(self):
        return self.values
    
    def __abs__(self):
        return self._d["current_distance"] * self.distance_weight + \
               self._d["current_complexity_distance"] * self.complexity_distance_weight
    
    def __le__(self, other: "TileInstance"):
        if not isinstance(other, TileInstance):
            raise TypeError(f"'<=' not supported between instances of 'TileInstance' and '{type(other)}'")

        return abs(self) <= abs(other)
    
    def __lt__(self, other:"TileInstance"):
        if not isinstance(other, TileInstance):
            raise TypeError(f"'<' not supported between instances of 'TileInstance' and '{type(other)}'")

        return abs(self) < abs(other)
    
    
    def __ge__(self, other:"TileInstance"):
        if not isinstance(other, TileInstance):
            raise TypeError(f"'>=' not supported between instances of 'TileInstance' and '{type(other)}'")

        return abs(self) >= abs(other)
    
    def __gt__(self, other:"TileInstance"):
        if not isinstance(other, TileInstance):
            raise TypeError(f"'>' not supported between instances of 'TileInstance' and '{type(other)}'")

        return abs(self) > abs(other)


class PhonemeTrie:
    def __init__(self):
        self.root = TrieNode()
        self.pdm = PhonemeDistanceMatrix(
            os.path.join("assets", "arpabet_delta_matrix.csv"))

        self._tile_started = False
        self._n_iter = 2250
        self._heap = []
        self.result_buffer = {}


        #* scoring parameters
        
        #* complexity
        self.length_factor = 6
        self.exponent = 1.7
        # we divide the length_factor by the number of phonemes
        # then raise it to the power of the exponent to extremise values.
        # This increases complexity as it incentivises longer words.
        # higher length factors means shorter words are penalised more.
        self.cpw_threshold = self._calculate_complexity_distance(2)  # complexity per word threshold
        # if we have a bunch of two letter words we discard them
        
        #* strength
        self.max_children_checked = 5
        # the max children checked is a useful measurement for strength as only
        # the most closely aligned phonemes will advance to the next recursive
        # step
        self.dpw_threshold = 10  # distance per word threshold
        # near the mean for 'closely fitting phonemes'
        # The fewer children we proceed with yields increased strength
        # as only the most closely fitting phonemes will continue.
        # But also leads to reduced complexity as small single phoneme
        # words will be able to score 0.

        # use this for debugging mainly
        self._max_print_depth = 50
        self._current_print_depth = 0
        
        self._cached_words:dict[TrieNode, list[str]] = {}
        # everytime we fetch all possible words from a node, we cache the
        # result to be re-used. This cuts time down for a repeated search by
        # two orders of magnitude 

    def __str__(self) -> str:
        self._current_print_depth = 0
        lines = []
        self._str_helper(self.root, prefix="", lines=lines, is_root=True)
        return "\n".join(lines)

    def _str_helper(self, node, prefix, lines, is_root):
        if self._current_print_depth > self._max_print_depth:
            return None

        self._current_print_depth += 1

        children = list(node.children.items())[:self._max_print_depth]

        if is_root:
            lines.append("ROOT")

        for i, (phoneme, child) in enumerate(children):
            is_last_child = (i == len(children) - 1)
            connector = "└── " if is_last_child else "├── "
            label = f"{str(phoneme)}  {child.words}" if child.words else str(
                phoneme)
            lines.append(f"{prefix}{connector}{label}")

            extension = "    " if is_last_child else "│   "
            self._str_helper(child, prefix + extension, lines, is_root=False)
            
    @staticmethod
    def _remove_comments(s:str) -> str:
        return s.split("#")[0].strip()
    
    @staticmethod
    def create(filepath):
        
        with open(filepath, "r") as f:
            text = f.read()
    
            cmudict = text.splitlines()
    
        trie = PhonemeTrie()
    
        for entry in cmudict:
            removed_comments = PhonemeTrie._remove_comments(entry)
            if removed_comments:
                _entry = removed_comments.split(" ")
                word = _entry[0]
                phonemes = _entry[1:]
                trie.insert(word=word, phonemes=phonemes)
    
        return trie
        
    def pickle(self, outputName):
        import pickle
        
        with open(os.path.join("data", outputName + ".pkl"), "wb") as file:
            pickle.dump(self, file)
        

    def insert(self, phonemes: list[str], word: str):
        """Insert a word indexed by its phoneme sequence."""

        node = self.root
        for p in phonemes:

            # get the components of the phoneme
            string = p
            stress = -1
            if p[-1].isnumeric():
                stress = int(p[-1])
                string = p[:-1]
            phoneme = Phoneme(string=string, stress=stress)

            # check if new child needs to be created
            if phoneme not in node.children:
                node.children[phoneme] = TrieNode()

            # go to the next node
            node = node.children[phoneme]

        node.words.append(word)  # terminal node stores the word

    def find_words_at_prefix(self, phonemes: list[Phoneme]) -> list[str]:
        """Return all words whose phoneme sequence exactly matches the given prefix."""
        node = self.root
        for phoneme in phonemes:
            if phoneme not in node.children:
                return []
            node = node.children[phoneme]
        return node.words  # only words that terminate exactly here

    def find_tilings(self, phonemes: list[Phoneme], n=None) -> dict[tuple[str, ...], tuple[float, float]]:
        """
        Find all ways to tile the phoneme sequence with known words.
        Returns a list of sentences (each sentence is a list of words).
        """

        # we want to have options to be able to check for
        # complexity and strength which we can pass into the helper _tile

        
        self.tile_start(phonemes)
        while self._tile_started:
            # print("a")
            self.tile_ticker(n)
            # print(len(self._heap))
        return self.result_buffer

    
    def tile_start(self, phonemes: list[Phoneme]):
        self._tile_started = True
        self._heap = []
        root = TileInstance(phonemes, 0, self.root, [], False, 0, 1, 0)
        heapq.heappush(self._heap, root)
    
    def tile_ticker(self, n=None):
        """return finished results"""
        if n is None:
            n = self._n_iter
        
        if not self._tile_started:
            return None
        
        
        for _ in range(n):
            if not self._heap:
                self._tile_started = False
                return None
            t = heapq.heappop(self._heap)
            res = self._tile(*t.to_tile())
            if res is not None:
                self.result_buffer[res[0]] = res[1]
        

    def get_all_words(self, start_node: TrieNode | None = None, inclusive: bool = True) -> list[str]:

        if start_node is None:
            start_node = self.root
        
        try:
            words = self._cached_words[start_node]
            return list(words)
        except KeyError:
            pass

        words = []
        stack: list[TrieNode] = [start_node]

        while stack:
            node = stack.pop()

            # check if we want the first node's words
            if node != start_node or inclusive:
                words.extend(node.words)

            stack.extend(node.children.values())

        self._cached_words[start_node] = words
        
        return words
    
    def _calculate_complexity_distance(self, current_phoneme_number):
        child_complexity = (self.length_factor ** self.exponent) / (current_phoneme_number ** self.exponent)
        # print("calculating", current_phoneme_number, child_complexity)
        return child_complexity

    def _tile(self, phonemes: list[Phoneme], position: int,
              current_node: TrieNode, current_sentence: list[str],
              word_added: bool,
              current_distance: float = 0,
              current_phoneme_number: int = 1,
              current_complexity_distance: float = 0):
        """Recursively tiles the list of phonemes with a list of words

        :param phonemes: the list of phonemes to tile
        :type phonemes: list[Phoneme]
        :param position: the location to start tiling
        :type position: int
        :param current_node: node of the Trie to start
        :type current_node: TrieNode
        :param current_sentence: the current sentence accumulated
        :type current_sentence: list[str]
        :param word added: if a word was just added
        :type word added: bool
        :param current_distance: the distance of the current sentence
        :type current_distance: float
        :param current_phoneme_number: number of phonemes in the current word
        :type current_distance: int
        """

        # check we have reached the end
        if position >= len(phonemes):

            # check enough syllables to tile sentence already
            # i.e. we just added a word to the sentence
            if word_added:
                # add the accumulated sentence to the results
                result = tuple(current_sentence)
                distances = (current_distance, current_complexity_distance)

            else:
                # flush the rest of the node and add to results
                remaining_words = self.get_all_words(current_node, False)
                
                if not remaining_words:
                    return None
                
                # add some value to current complexity
                added_complexity = self._calculate_complexity_distance(current_phoneme_number)
                
                #! temporarily cap number of leftover words
                result = tuple([*current_sentence, tuple(remaining_words[:5])])
                distances = (current_distance, current_complexity_distance+added_complexity)

            return (result, distances)
        
            
        # check node has no more children
        if not current_node.children:
            # do not add the accumulated sentence as there are no possible
            # sentences down this branch which can tile the phonemes
            return None

        # calculate the distance per word
        if current_sentence:
            if current_distance / len(current_sentence) >= self.dpw_threshold:
                return None
        
        # calculate the complexity distance per word (as long as over 3 words)
        # this means we are more likely to accept sentences starting with
        # short words
        if len(current_sentence) >= 3:
            if current_complexity_distance / len(current_sentence) >= self.cpw_threshold:
                return None

        # get the next phoneme
        phoneme = phonemes[position]
        # print("next phoneme:", phoneme)

        # score against all children
        scored_children: list[tuple[Phoneme, float]] = []
        for child_phoneme, child_node in current_node.children.items():

            # calculate strength
            child_distance = phoneme.distance(child_phoneme, self.pdm)

            scored_children.append((child_phoneme, child_distance))

        # take the lowest distances
        scored_children.sort(key=lambda x: x[1])
        # ? temporary solution -> perhaps move to proportional system
        idx = min(self.max_children_checked, len(scored_children))
        nodes_to_check = scored_children[:idx]

        # print(nodes_to_check)

        for child_phoneme, child_distance in nodes_to_check:
            # check there are terminating words
            words = current_node.children[child_phoneme].words

            if words:
                for word in words:

                    # calculate complexity
                    # longer words means lower distance
                    
                    child_complexity_distance = self._calculate_complexity_distance(
                        current_phoneme_number)

                    # tile on root node
                    t = TileInstance(
                        phonemes=phonemes,
                        position=position+1,
                        current_node=self.root,
                        current_sentence=current_sentence + [word],
                        word_added=True,
                        current_distance=current_distance + child_distance,
                        current_phoneme_number=1,
                        current_complexity_distance=current_complexity_distance + child_complexity_distance
                        )
                    
                    heapq.heappush(self._heap, t)

            # then tile on child node
            t = TileInstance(
                phonemes=phonemes,
                position=position+1,
                current_node=current_node.children[child_phoneme],
                current_sentence=current_sentence,
                word_added=False,
                current_distance=current_distance + child_distance,
                current_phoneme_number=current_phoneme_number + 1,
                current_complexity_distance=current_complexity_distance
            )
            heapq.heappush(self._heap, t)







if __name__ == "__main__":

    t = PhonemeTrie.create(os.path.join("data", "cmudict.txt"))
    t.pickle("test")
