"""
To test the Trie data structure and its methods
"""
import inspect
import time

import pytest

from algorithm.trie import TrieNode, Trie

class TestTrieNode:
    """
    Test functionalities of TrieNode
    """
    @staticmethod
    def test_trienode_basics():
        """
        Test whether node is generated as required
        """
        node = TrieNode()
        assert node.is_end_of_the_word is False
        assert None in node.children

class TestTrieDS:
    """
    Test functionalities of Trie data structure
    """
    @staticmethod
    def test_trie_char_to_index():
        """
        Test functionalities of Trie data structure
        """
        assert Trie.char_to_index('a') == 0
        assert Trie.char_to_index('d') == 3
        assert Trie.char_to_index('z') == 25

    @staticmethod
    def test_trie_get_new_node():
        """
        Test functionalities of Trie data structure
        """
        node = Trie.get_new_node()
        assert node.is_end_of_the_word is False
        assert None in node.children

    @staticmethod
    def test_trie_insert1():
        """
        test insert conditions
        """
        trie_ds = Trie()
        insert_element = "a"
        trie_ds.insert(insert_element)
        assert trie_ds.root.children[Trie.char_to_index(insert_element)] is not None

    @staticmethod
    def test_trie_insert2():
        """
        test insert conditions
        """
        trie_ds = Trie()
        insert_element = "z"
        trie_ds.insert(insert_element)
        assert trie_ds.root.children[Trie.char_to_index(insert_element)] is not None

    @staticmethod
    def test_trie_search1():
        """
        test search conditions
        """
        trie_ds = Trie()
        insert_element = "z"
        trie_ds.insert(insert_element)
        assert trie_ds.search(insert_element) is True

    @staticmethod
    def test_trie_search2():
        """
        test search conditions
        """
        trie_ds = Trie()
        insert_element = "zazzfgdi"
        trie_ds.insert(insert_element)
        assert trie_ds.search(insert_element) is True

    @staticmethod
    def test_trie_search3():
        """
        test search conditions
        """
        trie_ds = Trie()
        assert trie_ds.search("random") is False

    @staticmethod
    def test_trie_search4():
        """
        test search conditions
        """
        trie_ds = Trie()
        assert trie_ds.search("jfdhjekjebt") is False

    @staticmethod
    def test_trie_searh_multiword1():
        """
        test search conditions for multiwords
        """
        trie_ds = Trie()
        insert_element1 = "a"
        insert_element2 = "z"
        trie_ds.insert(insert_element1)
        trie_ds.insert(insert_element2)
        assert trie_ds.search_multi_words(insert_element1 + insert_element2) is True

    @staticmethod
    def test_trie_searh_multiword2():
        """
        test search conditions for multiwords: what if string is empty

        #120 intentional semantic change: insert('') now raises
        ValueError (was: marked root end-of-word, asserted by #68-era
        tests), so '' here is only an empty suffix of the searched
        string; the multiword assertion itself is unchanged.
        """
        trie_ds = Trie()
        insert_element1 = "a"
        insert_element2 = ""
        trie_ds.insert(insert_element1)
        assert trie_ds.search_multi_words(insert_element1 + insert_element2) is True

    @staticmethod
    def test_trie_searh_multiword3():
        """
        test search conditions for multiwords: what if string is empty

        #120 intentional semantic change: insert('') now raises
        ValueError (was: marked root end-of-word, asserted by #68-era
        tests), so '' here is only an empty prefix of the searched
        string; the multiword assertion itself is unchanged.
        """
        trie_ds = Trie()
        insert_element1 = ""
        insert_element2 = "z"
        trie_ds.insert(insert_element2)
        assert trie_ds.search_multi_words(insert_element1 + insert_element2) is True

    @staticmethod
    def test_trie_searh_multiword4():
        """
        test search conditions for multiwords: general case
        """
        trie_ds = Trie()
        insert_element1 = "apple"
        insert_element2 = "zelle"
        trie_ds.insert(insert_element1)
        trie_ds.insert(insert_element2)
        assert trie_ds.search_multi_words(insert_element1 + insert_element2) is True

    @staticmethod
    def test_trie_insert_backtick_raises_and_leaves_trie_unchanged():
        """
        '`' (ord-96 -> index -1) must not alias 'z' (issue #68):
        insert raises ValueError before touching children.
        """
        trie_ds = Trie()
        with pytest.raises(ValueError):
            trie_ds.insert("`")
        assert trie_ds.search("z") is False
        assert all(child is None for child in trie_ds.root.children)
        assert trie_ds.root.is_end_of_the_word is False

    @staticmethod
    def test_trie_search_backtick_raises():
        """
        Searching for '`' raises ValueError instead of matching 'z' (#68).
        """
        trie_ds = Trie()
        trie_ds.insert("z")
        with pytest.raises(ValueError):
            trie_ds.search("`")
        assert trie_ds.search("z") is True

    @staticmethod
    def test_trie_insert_mixed_az_backtick_raises_unchanged():
        """
        'az`' is rejected wholesale: no partial 'a'/'z' nodes are left (#68).
        """
        trie_ds = Trie()
        with pytest.raises(ValueError):
            trie_ds.insert("az`")
        assert trie_ds.search("az") is False
        assert trie_ds.search("a") is False
        assert all(child is None for child in trie_ds.root.children)

    @staticmethod
    def test_trie_insert_empty_raises_and_leaves_trie_unchanged():
        """
        insert('') raises ValueError with no state mutation (#120
        criterion 1): root is not marked end-of-word, so search('')
        stays False on a fresh Trie. Intentional change from the
        #68-era semantics where insert('') marked the root.
        """
        trie_ds = Trie()
        with pytest.raises(ValueError):
            trie_ds.insert("")
        assert trie_ds.search("") is False
        assert trie_ds.root.is_end_of_the_word is False
        assert all(child is None for child in trie_ds.root.children)

    @staticmethod
    def test_trie_insert_non_string_raises_type_error_naming_str():
        """
        Non-string keys raise TypeError naming str, with no mutation
        (#120 criterion 1); a list like ['a'] must not iterate-insert.
        """
        for bad in (None, 123, ["a"]):
            trie_ds = Trie()
            with pytest.raises(TypeError, match="str"):
                trie_ds.insert(bad)
            assert trie_ds.search("") is False
            assert trie_ds.search("a") is False
            assert trie_ds.root.is_end_of_the_word is False
            assert all(child is None for child in trie_ds.root.children)

    @staticmethod
    def test_trie_search_multiword_helloworld_and_fallthrough():
        """
        Multi-word split (helloworld), case-insensitive input, and
        end-of-word fallthrough: an early end-of-word whose suffix
        fails must not stop a longer word from matching (#125).
        Also locks the pre-rewrite invalid-character equivalence:
        '`' raises when reached, 'b`' returns False (missing child
        encountered first) -- probed exhaustively before the rewrite.
        """
        trie_ds = Trie()
        trie_ds.insert("hello")
        trie_ds.insert("world")
        assert trie_ds.search_multi_words("helloworld") is True
        assert trie_ds.search_multi_words("HELLOworld") is True
        assert trie_ds.search_multi_words("helloworldx") is False
        assert trie_ds.search_multi_words("") is False
        fall = Trie()
        fall.insert("a")
        fall.insert("abc")
        assert fall.search_multi_words("abc") is True
        assert fall.search_multi_words("ab") is False
        with pytest.raises(ValueError):
            fall.search_multi_words("`")
        only_a = Trie()
        only_a.insert("a")
        assert only_a.search_multi_words("b`") is False

    @staticmethod
    def test_trie_search_multiword_empty_fresh_trie_false():
        """search_multi_words('') on a fresh Trie is False (#125)."""
        assert Trie().search_multi_words("") is False

    @staticmethod
    def test_trie_search_multiword_adversarial_timing():
        """
        a/aa/aaa with 'a'*40+'b' returns False in under 1s (#125
        criterion 2); the recursive version exceeded a 10s timeout
        at 'a'*30+'b' (2.30s at 'a'*24+'b').
        """
        trie_ds = Trie()
        for word in ("a", "aa", "aaa"):
            trie_ds.insert(word)
        start = time.perf_counter()
        assert trie_ds.search_multi_words("a" * 40 + "b") is False
        assert time.perf_counter() - start < 1.0

    @staticmethod
    def test_trie_search_multiword_deep_no_recursion_error():
        """Only 'a' inserted: 'a'*5000 returns True (#125 criterion 3)."""
        trie_ds = Trie()
        trie_ds.insert("a")
        assert trie_ds.search_multi_words("a" * 5000) is True

    @staticmethod
    def test_trie_search_multiword_is_not_recursive():
        """
        No recursive call remains inside search_multi_words (#125
        criterion 4): the method definition is the only occurrence
        of its own name-with-paren in its source.
        """
        source = inspect.getsource(Trie.search_multi_words)
        assert source.count("search_multi_words(") == 1
        assert "self.search_multi_words" not in source
