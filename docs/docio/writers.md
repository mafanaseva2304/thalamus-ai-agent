# Writers: экспорт промежуточных результатов

`thalamus.docio.writers.writers`:

* `write_markdown(doc_dir: Path, chunks: List[Chunk])`  
  Сшивает markdown из чанков. Заголовки (`ChunkType.HEADING`) поднимаются до `#`

* `write_chunks_jsonl(doc_dir: Path, chunks: List[Chunk])`  
  Структура строки:
    ```json
    {"id": "<chunk_id>", "text": "<chunk_text>", "meta": {...}}
    ```

* `write_tables(doc_dir: Path, tables: List[TableBlock])`
    Для каждой таблицы создает:
    * `tables/table_<page>_<i>.csv`
    * `tables/table_<page>_<i>.md` — предпросмотр/редактирование

# Примечания

* Кодировке уделяется внимание (UTF-8)
* CSV и markdown создаются максимально плоскими, без специфичных расширений



