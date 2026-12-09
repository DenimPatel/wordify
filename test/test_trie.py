"""
To test the Trie data structure and its methods
"""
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
