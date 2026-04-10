# Built-in modules
from typing import *
from functools import lru_cache
import re
import itertools
from collections import deque

# External modules
import spacy.tokens

from src.config import settings


class Settings:
    CHUNK_SIZE = settings.CHUNK_SIZE
    MODEL_NAME = settings.MODEL_NAME
    lemmatizer = spacy.load(MODEL_NAME, disable=["ner", "parser", "attribute_ruler"])
    WINDOW_SIZE_MULTIPLIER = settings.WINDOW_SIZE_MULTIPLIER
GlobalVars = Settings()

# Space for fine-tuning
def validate_token(token: spacy.tokens.Token) -> bool:
    return token.is_alpha and not token.is_stop and not token.is_punct and not token.is_space


@lru_cache(maxsize=1)
def lemmatize_text(text: str, validator: Callable = validate_token) -> List[Tuple[str, int]]:
    global GlobalVars

    def lemmatize(some_text: str, offset: int = 0) -> List[Tuple[str, int]]:
        res = []
        some_doc = GlobalVars.lemmatizer(some_text)
        for token in some_doc:
            if validator(token):
                global_idx = token.idx + offset
                res.append((token.lemma_.lower(), global_idx))
        return res

    if len(text) < GlobalVars.CHUNK_SIZE:
        return lemmatize(text)
    lemmatized_data, i = [], 0
    while i < len(text):
        if text[i] in ("\n", " "):
            next_symb = re.search(r"\S", text[i:])
            if not next_symb:
                break
            i += next_symb.start()
        chunk_end = text.rfind("\n", i, i + GlobalVars.CHUNK_SIZE)
        if chunk_end == -1:
            chunk_end = text.rfind(' ', i, i + GlobalVars.CHUNK_SIZE)
            if chunk_end == -1:
                chunk_end = i + GlobalVars.CHUNK_SIZE
        chunk = text[i: chunk_end]
        lemmatized_data.extend(lemmatize(chunk, offset=i))
        i = chunk_end
    return lemmatized_data


def count_groups(sets: List[Set[int]], width: int) -> List[int]:
    """
    Ищет группы слов в пределах окна `width`.
    Возвращает список индексов (середины найденных окон).
    """
    if not sets:
        return []
    n, items = len(sets), [(v, sid) for sid, s in enumerate(sets) for v in s]
    items.sort()
    cnt, covered, window = [0] * n, 0, deque()
    match_indices = []
    for v, sid in items:
        window.append((v, sid))
        if cnt[sid] == 0:
            covered += 1
        cnt[sid] += 1

        while window and (abs(window[-1][0] - window[0][0]) >= width):
            lv, lid = window.popleft()
            cnt[lid] -= 1
            if cnt[lid] == 0:
                covered -= 1

        if covered == n:
            center_idx = (window[0][0] + window[-1][0]) // 2
            match_indices.append(center_idx)
            cnt, covered = [0] * n, 0
            window.clear()

    return match_indices


def find_all_occurs(text: str, substr: str, lemmatize: bool = False, validator: Callable = validate_token) -> List[int]:
    """
    :param text: Source text (haystack)
    :param substr: Substring (needle)
    :param lemmatize: Use lemmas
    :param validator: Function to validate tokens (to exclude stopwords, punctuation, etc.)
    :return: Number of occurrences
    """
    global GlobalVars
    if not substr or not text:
        return []

    if not lemmatize:
        return [m.start() for m in re.finditer(f'(?={re.escape(substr)})', text, re.IGNORECASE)]

    parsed_substr = GlobalVars.lemmatizer(substr)
    target_tokens, occurs = substr.split(), []
    for i in range(len(target_tokens)):
        target_lemma: str = parsed_substr[i].lemma_
        lemmatized_text = lemmatize_text(text, validator=validator)
        lemma_indices = {idx for lemma, idx in lemmatized_text if lemma == target_lemma}

        if not lemma_indices:
            return []

        occurs.append(lemma_indices)

    window_width = max(150, len(substr) * GlobalVars.WINDOW_SIZE_MULTIPLIER)
    matches_indices = count_groups(occurs, window_width)
    return matches_indices


def get_most_specific_tokens(src: str, tokens: List[spacy.tokens.Token] | spacy.tokens.doc.Doc, validator: Callable = validate_token,
                             fixed_ners: bool = True, include_ner_types: List[str] = None) -> List[spacy.tokens.Token]:
    """
    :param src: Source text (haystack)
    :param tokens: Doc tokens list (needle)

    :param validator: Function to validate tokens (to exclude stopwords, punctuation, etc.)
    :param fixed_ners: If True, named entities would be forced to be in the answer to prevent losing critical information
    :param include_ner_types: Provide a list of NER types to be considered as NERs (e.g. ["PER", "ORG", "LOC"])
    :return: Most specific token(-s) out of given (min but not zero occurrences)
    """
    if not isinstance(tokens, list) and not isinstance(tokens, spacy.tokens.doc.Doc):
        raise TypeError("Field 'tokens' must be a list or a spacy Doc")
    if not tokens or not src.strip():
        return []

    tokens_to_be_combined, fixed_tokens = [], []
    if fixed_ners:
        for token in tokens:
            if not validator(token):
                continue

            if len(token.ent_type_) > 1:
                
                if include_ner_types is not None:
                    if not any([1 for tp in include_ner_types if token.ent_type_.startswith(tp)]):
                        tokens_to_be_combined.append(token.i)
                        continue
                fixed_tokens.append(token)
                continue

            tokens_to_be_combined.append(token.i)
    else:
        for token in tokens:
            if validator(token):
                tokens_to_be_combined.append(token.i)

    best_combination = [ None, 10**6 ]
    for amount_tokens in range( 1, len(tokens_to_be_combined) + 1 ):
        for comb in itertools.combinations( tokens_to_be_combined, amount_tokens ):
            current_tokens = [ tokens[c].text for c in comb ] + [t.text for t in fixed_tokens]
            occurrences = len( find_all_occurs( src, " ".join(current_tokens),
                                           lemmatize=True, validator=validator) )

            if 0 < occurrences < best_combination[1]:
                best_combination = [ comb, occurrences ]
    
    if best_combination[0] is None:
        return []
    return sorted([ tokens[c] for c in best_combination[0] ] + fixed_tokens, key=lambda t: t.i)
