def split_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50
) -> list[str]:

    if not isinstance(text, str):
        raise TypeError("text must be a string")

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    chunks = []

    start = 0

    while start < len(text):

        end = start + chunk_size

        chunk = text[start:end]

        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks

def split_long_sentence(
    sentence: str,
    chunk_size: int,
    overlap: int
) -> list[str]:

    if not isinstance(sentence, str):
        raise TypeError("sentence must be a string")

    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool):
        raise TypeError("chunk_size must be an integer")

    if not isinstance(overlap, int) or isinstance(overlap, bool):
        raise TypeError("overlap must be an integer")

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    words = sentence.split()

    chunks = []
    start = 0

    while start < len(words):

        current_chunk = []

        # 盡可能加入完整單字
        for i in range(start, len(words)):

            candidate = " ".join(
                current_chunk + [words[i]]
            )

            if len(candidate) <= chunk_size:
                current_chunk.append(words[i])
            else:
                break

        # 如果單一單字就超過限制，才按字元切割
        if not current_chunk:
            word = words[start]

            chunks.append(word[:chunk_size])

            remaining = word[chunk_size:]

            if remaining:
                words[start] = remaining
            else:
                start += 1

            continue

        chunks.append(" ".join(current_chunk))

        # 已經處理完所有單字
        if start + len(current_chunk) >= len(words):
            break

        # 決定下一個 Chunk 的起點
        next_start = start + len(current_chunk)

        overlap_length = 0
        overlap_start = next_start

        for i in range(next_start - 1, start - 1, -1):

            word_length = len(words[i])

            added_length = (
                word_length + 1
                if overlap_length > 0
                else word_length
            )

            if overlap_length + added_length > overlap:
                break

            overlap_length += added_length
            overlap_start = i

        # 如果沒有完整單字能符合 overlap，
        # 至少保留前一個完整單字
        # 如果沒有完整單字能符合 overlap，
        # 只有在前一個單字與下一個單字能一起放入 Chunk 時，
        # 才保留前一個單字，避免無限迴圈
        if overlap > 0 and overlap_start == next_start:

            previous_word = words[next_start - 1]
            next_word = words[next_start]

            if len(previous_word) + 1 + len(next_word) <= chunk_size:
                overlap_start = next_start - 1

        start = overlap_start

    return chunks

import re


def split_text_by_sentences(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50
) -> list[str]:

    if not isinstance(text, str):
        raise TypeError("text must be a string")

    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool):
        raise TypeError("chunk_size must be an integer")

    if not isinstance(overlap, int) or isinstance(overlap, bool):
        raise TypeError("overlap must be an integer")

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    sentences = re.split(
        r"(?<=[.!?。！？])\s+|\n+",
        text.strip()
    )

    sentences = [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]

    # 將超過 chunk_size 的句子切成較小片段
    processed_sentences = []

    for sentence in sentences:

        if len(sentence) > chunk_size:

            processed_sentences.extend(
                split_long_sentence(
                    sentence,
                    chunk_size,
                    overlap
                )
            )

        else:
            processed_sentences.append(sentence)

    sentences = processed_sentences

    chunks = []
    current_sentences = []
    current_length = 0

    for sentence in sentences:

        sentence_length = len(sentence)

        added_length = (
            sentence_length + 1
            if current_sentences
            else sentence_length
        )

        if current_length + added_length <= chunk_size:

            current_sentences.append(sentence)
            current_length += added_length

        else:

            if current_sentences:
                chunks.append(" ".join(current_sentences))

            # 保留上一個 Chunk 的尾端句子作為 Overlap
            overlap_sentences = []
            overlap_length = 0

            for previous_sentence in reversed(current_sentences):

                separator_length = 1 if overlap_sentences else 0

                if overlap_length + len(previous_sentence) + separator_length > overlap:
                    break

                overlap_sentences.insert(0, previous_sentence)

                overlap_length += len(previous_sentence) + separator_length

            current_sentences = overlap_sentences
            current_length = overlap_length

            # 確認保留 Overlap 後，是否還能放入新句子
            added_length = (
                sentence_length + 1
                if current_sentences
                else sentence_length
            )

            if current_length + added_length > chunk_size:
                # Overlap 和新句子無法同時放入時，放棄 Overlap
                current_sentences = []
                current_length = 0

                added_length = sentence_length

            # 加入新句子
            current_sentences.append(sentence)
            current_length += added_length

    if current_sentences:
        chunks.append(" ".join(current_sentences))

    return chunks