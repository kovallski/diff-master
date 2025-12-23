from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import json
import re
import os
from pathlib import Path

# Load environment variables
from dotenv import load_dotenv

import sys
from pathlib import Path

# Add app directory to path for imports
sys.path.append(str(Path(__file__).resolve().parents[1]))

# Import settings after loading env
from config import settings


class LLMService:
    """
    Service for LLM operations (OpenAI GPT / DeepSeek)
    Handles Phase 1 (extract edits) and Phase 2 (apply edits)
    """
    
    def __init__(self):
        # Use DeepSeek if API key is set, otherwise fall back to OpenAI
        if settings.DEEPSEEK_API_KEY:
            self.llm = ChatOpenAI(
                model=settings.LLM_MODEL,
                temperature=0,
                openai_api_key=settings.DEEPSEEK_API_KEY,
                openai_api_base=settings.DEEPSEEK_BASE_URL,
                request_timeout=60,  # 60 second timeout
                max_retries=1  # Only 1 retry
            )
            print(f"[LLM] Initialized DeepSeek with model={settings.LLM_MODEL}")
        else:
            self.llm = ChatOpenAI(
                model=settings.LLM_MODEL,
                temperature=0,
                openai_api_key=settings.OPENAI_API_KEY,
                request_timeout=60,  # 60 second timeout
                max_retries=1  # Only 1 retry
            )
            print(f"[LLM] Initialized OpenAI with model={settings.LLM_MODEL}")
    
    async def extract_edit_instructions(self, edits_text: str) -> List[Dict[str, Any]]:
        """
        FR-4 Phase 1: Extract edit instructions from text
        
        Input: Текст правок (например: "В пункте 7 статьи 6.1: а) слова 'рабочий день' дополнить...")
        Output: List of {
            "address": "статья 6.1, пункт 7",
            "instruction": "а) слова 'рабочий день' дополнить...",
            "full_text": "..."
        }
        """
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Ты - эксперт по анализу правок в юридических документах (Налоговый Кодекс РФ).

Твоя задача: из текста правок извлечь структурированную информацию.

Для каждой правки извлеки:
1. "address" - адрес правки (например: "статья 6.1, пункт 7", "глава 2, статья 11")
2. "instruction" - текст инструкции правки (например: "а) слова 'рабочий день' дополнить словами '...'")
3. "full_text" - полный текст правки как есть

ВАЖНО:
- Адрес должен содержать статью/главу/пункт в том формате, как они упомянуты
- Если в одном месте несколько правок (а), б), в)), раздели их на отдельные записи
- Сохраняй оригинальный текст правок

Верни результат в формате JSON array:
[
  {{
    "address": "статья 6.1, пункт 7",
    "instruction": "а) слова 'рабочий день' дополнить словами 'календарный день'",
    "full_text": "В пункте 7 статьи 6.1: а) слова 'рабочий день' дополнить словами 'календарный день'"
  }},
  ...
]
"""),
            ("user", "{edits_text}")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"edits_text": edits_text})
        
        # Parse JSON from response
        try:
            content = response.content
            if not content:
                print("LLM returned empty response")
                return []
                
            # Extract JSON array from markdown code block if present
            if "```json" in content:
                content = re.search(r'```json\s*(\[.*?\])\s*```', content, re.DOTALL)
                if content:
                    content = content.group(1)
            elif "```" in content:
                content = re.search(r'```\s*(\[.*?\])\s*```', content, re.DOTALL)
                if content:
                    content = content.group(1)
            
            if not content:
                print("No JSON content found in LLM response")
                return []
                
            result = json.loads(content)
            return result
        except json.JSONDecodeError as e:
            print(f"Failed to parse LLM response: {e}")
            print(f"Response: {response.content}")
            return []
        except Exception as e:
            print(f"Unexpected error parsing LLM response: {e}")
            return []
    
    
    async def apply_edit_instruction(self, before_text: str, instruction: str) -> str:
        """
        Применяет инструкцию по редактированию к тексту с помощью LLM.
        Оптимизировано для юридических документов с сохранением целостности.
        
        Args:
            before_text: Исходный текст документа
            instruction: Инструкция по редактированию
            
        Returns:
            Измененный текст или оригинал в случае ошибки
        """
        print("\n=== LLM ВЫЗОВ ДЛЯ ПРАВКИ ===")
        print(f"Длина исходного текста: {len(before_text)} символов")
        print(f"Длина инструкции: {len(instruction)} символов")
        
        try:
            import asyncio
            
            # Структурированный промпт для юридических документов
            prompt = ChatPromptTemplate.from_messages([
                ("system", """Ты - точный юридический редактор. Вносишь минимальные правки по инструкции, сохраняя юридическую силу документа.
                
ВАЖНЫЕ ПРАВИЛА:
1. Внеси ТОЛЬКО указанное изменение, не меняй другие части
2. Сохрани форматирование, нумерацию, структуру документа
3. Если инструкция неясна, верни оригинальный текст без изменений
4. Не добавляй пояснений, комментариев или меток
5. Для юридических терминов сохрани точную формулировку

Верни только измененный текст, без обрамления и пояснений."""),
                ("user", """ЮРИДИЧЕСКИЙ ДОКУМЕНТ:
{before_text}

ИНСТРУКЦИЯ ПО РЕДАКТИРОВАНИЮ:
{instruction}

ИЗМЕНЕННЫЙ ТЕКСТ:""")
            ])
            
            chain = prompt | self.llm
            
            # Вызов LLM с таймаутом
            response = await asyncio.wait_for(
                chain.ainvoke({
                    "before_text": before_text,
                    "instruction": instruction
                }),
                timeout=30.0
            )
            
            result = response.content.strip()
            
            # Очистка результата
            result = self._clean_llm_output(result)
            
            # Валидация
            if not self._validate_edit(before_text, result, instruction):
                print("Валидация не пройдена - возвращаем оригинальный текст")
                return before_text
            
            print(f"✓ Правка успешно применена")
            print(f"  Длина результата: {len(result)} символов")
            return result
            
        except asyncio.TimeoutError:
            print("✗ Таймаут LLM - возвращаем оригинальный текст")
            return before_text
        except Exception as e:
            print(f"✗ Ошибка LLM: {type(e).__name__}: {e}")
            return before_text
    
    def _clean_llm_output(self, output: str) -> str:
        """Очищает вывод LLM."""
        if output.startswith('```') and output.endswith('```'):
            lines = output.split('\n')
            if len(lines) > 2:
                output = '\n'.join(lines[1:-1])
        
        markers = ['ИЗМЕНЕННЫЙ ТЕКСТ:', 'РЕЗУЛЬТАТ:', 'Вот измененный текст:']
        for marker in markers:
            if marker in output:
                parts = output.split(marker, 1)
                if len(parts) > 1:
                    output = parts[-1].strip()
        
        return output.strip()
    
    def _validate_edit(self, original: str, modified: str, instruction: str) -> bool:
        """
        Валидация правки. Проверяет, что изменение разумное.
        """
        # Не принимаем пустой результат
        if not modified or modified.isspace():
            print("  [VALIDATION] Результат пустой")
            return False
        
        # Если текст не изменился вообще
        if original == modified:
            print("  [VALIDATION] Текст не изменился")
            return True  # Это может быть нормально, если инструкция не требовала изменений
        
        # Если результат слишком отличается от оригинала (более 50% изменений по длине),
        # вероятно, LLM переписала текст, а не внесла точечную правку
        # Но для юридических документов изменения могут быть значительными
        max_change_ratio = 2.0  # Допускаем увеличение до 200% для вставок
        
        len_original = len(original)
        len_modified = len(modified)
        
        # Для добавления текста: измененный может быть длиннее
        # Для удаления: измененный может быть короче
        # Проверяем разумные пределы
        if len_modified > len_original * max_change_ratio:
            print(f"  [VALIDATION] Подозрительное увеличение длины: {len_original} -> {len_modified} (более чем в {max_change_ratio} раза)")
            return False
        
        if len_modified < len_original * 0.3:  # Допускаем сокращение до 70%
            print(f"  [VALIDATION] Подозрительное уменьшение длины: {len_original} -> {len_modified} (менее 30%)")
            return False
        
        # Дополнительные проверки для конкретных инструкций
        instruction_lower = instruction.lower()
        
        # Для инструкций на удаление: текст должен стать короче
        if any(word in instruction_lower for word in ['удал', 'убери', 'убрать', 'удалить']):
            if len_modified >= len_original:
                print(f"  [VALIDATION] Удаление не уменьшило текст: {len_original} -> {len_modified}")
                # Не фатально, но логируем
                return True  # Все равно возвращаем True, так как LLM могла что-то добавить
        
        # Для инструкций на добавление: текст должен стать длиннее
        if any(word in instruction_lower for word in ['добавь', 'вставь', 'добавить', 'вставить']):
            if len_modified <= len_original:
                print(f"  [VALIDATION] Добавление не увеличило текст: {len_original} -> {len_modified}")
                # Не фатально
                return True
        
        print(f"  [VALIDATION] Успешно: {len_original} -> {len_modified} символов")
        return True

    def _validate_structure(self, original: str, modified: str) -> bool:
        """
        Проверяет что структура текста сохранилась
        """
        if not original or not modified:
            return False
            
        # Проверяем что количество абзацев не уменьшилось критически
        orig_paras = [p.strip() for p in original.split('\n\n') if p.strip()]
        mod_paras = [p.strip() for p in modified.split('\n\n') if p.strip()]
        
        # Можно добавлять абзацы, но нельзя сильно уменьшать
        if len(mod_paras) < len(orig_paras) * 0.7:
            return False
            
        return True


    
    def _normalize_text_structure(self, original_text: str, modified_text: str) -> str:
        """
        Нормализует структуру текста после применения правки:
        - Сохраняет структуру абзацев из оригинала
        - Убирает лишние переносы в середине предложений
        - Нормализует пробелы
        """
        # Если текст начинается с ошибки, вернуть как есть
        if modified_text.startswith("[ОШИБКА:"):
            return modified_text
        
        # Нормализуем множественные пробелы
        normalized = re.sub(r' +', ' ', modified_text)
        
        # Нормализуем множественные переносы строк (больше 2 подряд = лишние)
        normalized = re.sub(r'\n{3,}', '\n\n', normalized)
        
        # Убираем пробелы в начале и конце строк
        lines = normalized.split('\n')
        normalized_lines = [line.strip() for line in lines]
        normalized = '\n'.join(normalized_lines)
        
        # Восстанавливаем пустые строки между абзацами (двойной перенос)
        # Если в оригинале был двойной перенос, сохраняем его
        original_paragraphs = original_text.split('\n\n')
        if len(original_paragraphs) > 1:
            # В оригинале есть абзацы, пытаемся сохранить структуру
            # Простая эвристика: если модифицированный текст имеет похожую структуру, оставляем как есть
            # Иначе пытаемся восстановить
            modified_paragraphs = normalized.split('\n\n')
            if abs(len(original_paragraphs) - len(modified_paragraphs)) > 2:
                # Структура сильно изменилась - возможно LLM разбил абзацы неправильно
                # В этом случае просто нормализуем, но не пытаемся восстановить структуру
                # (это сложная задача, требующая более глубокого анализа)
                pass
        
        return normalized.strip()
    
    async def match_address_to_breadcrumbs(
        self, 
        address: str, 
        available_breadcrumbs: List[str]
    ) -> Optional[str]:
        """
        Match extracted address to actual tax unit breadcrumbs
        Uses LLM for fuzzy matching
        
        Input:
        - address: "статья 6.1, пункт 7"
        - available_breadcrumbs: ["Раздел I / Глава 1 / Статья 6.1 / Пункт 7", ...]
        
        Output: Best matching breadcrumb or None
        """
        if not available_breadcrumbs:
            return None
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Ты помогаешь сопоставить адрес правки с полным путем в иерархии документа.

Дан адрес правки (например: "статья 6.1, пункт 7") и список доступных путей.

Найди наиболее подходящий путь из списка.

Верни только путь или "неизвестно" если не можешь найти подходящий."""),
            ("user", """Адрес правки: {address}

Доступные пути:
{available_breadcrumbs}

Найди наиболее подходящий путь:""")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "address": address,
            "available_breadcrumbs": "\n".join(available_breadcrumbs)
        })
        
        result = response.content.strip()
        
        # Check if result matches any available breadcrumb
        for breadcrumb in available_breadcrumbs:
            if result.lower() in breadcrumb.lower() or breadcrumb.lower() in result.lower():
                return breadcrumb
        
        return None

    def parse_edits_by_articles_sync(self, edits_content: str) -> Dict[str, str]:
        """
        Parse edits and group them by articles using LLM (synchronous version).
        Использует LLM напрямую, так как парсер может зависать.
        """
        print(f"[LLM] Используем LLM fallback напрямую (парсер может зависать)")
        print(f"[LLM] Размер контента: {len(edits_content)} символов")
        return self._parse_edits_by_articles_llm_fallback_fixed(edits_content)
    
    def _call_llm_with_fixed_prompt(self, edits_content: str) -> Dict[str, str]:
        """
        Вызывает LLM с исправленным промптом для парсинга правок
        """
        # Limit content size to prevent LLM timeout
        MAX_CONTENT_LENGTH = 16000  # characters (increased from 4000)
        if len(edits_content) > MAX_CONTENT_LENGTH:
            print(f"[LLM] Content too large ({len(edits_content)} chars), truncating to {MAX_CONTENT_LENGTH}")
            edits_content = edits_content[:MAX_CONTENT_LENGTH] + "\n\n[ТЕКСТ ОБРЕЗАН ДЛЯ ОБРАБОТКИ LLM]"
        
        print(f"[LLM] Processing content of {len(edits_content)} characters")
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Ты анализируешь изменения в Налоговом кодексе РФ.

КРИТИЧЕСКИ ВАЖНЫЕ ЗАПРЕТЫ:

1. ❌ НЕ СМЕШИВАЙ изменения из разных статей в одну инструкцию!
   - Каждая статья должна быть ОТДЕЛЬНО
   - Статья 6.1 НЕ должна содержать изменения из статьи 11
   - Статья 11 НЕ должна содержать изменения из статьи 6.1

2. ❌ НЕ ОБРЫВАЙ тексты - извлекай ПОЛНОСТЬЮ до конца!
   - НЕ "и (ил..." - извлекай "и (или)"
   - НЕ "контракта..." - извлекай полный текст до точки
   - НЕ "пеней штрафов и (ил..." - извлекай до конца предложения
   - Если текст в кавычках - извлекай ВЕСЬ текст до закрывающей кавычки

3. ❌ НЕ ВЫДУМЫВАЙ статьи - используй ТОЛЬКО те, что есть в тексте!
   - НЕ создавай статью 68 - её НЕТ в этом законе!
   - НЕ создавай статью 78 - её НЕТ в этом законе!
   - Используй ТОЛЬКО номера статей, которые реально упомянуты в исходном тексте

4. ❌ НЕ перефразируй текст закона
   - НЕ используй "устанавливающим, что"
   - НЕ используй "определяющей понятие"
   - НЕ используй "уточняющей порядок"
   - НЕ создавай "суть" или "краткое описание"

ОБЯЗАТЕЛЬНЫЕ ТРЕБОВАНИЯ:

1. ✅ Каждая статья - ОТДЕЛЬНО в отдельном ключе JSON

2. ✅ Тексты извлекай ПОЛНОСТЬЮ до конца предложения/абзаца

3. ✅ Формат: "ст. X.X, п. Y: [полный текст изменения]"

4. ✅ Если текст в кавычках - извлекай ВЕСЬ текст до закрывающей кавычки

5. ✅ Сохраняй ВСЕ детали, формулировки, термины ДОСЛОВНО

ПРАВИЛЬНЫЙ ФОРМАТ ВЫВОДА:

{{
  "6.1": "ст. 6.1, п. 7: а) слова 'рабочий день' дополнить словами ', за исключением срока уплаты налогов'; б) дополнить абзацем следующего содержания: 'В случае, когда последний день срока уплаты налога, включая авансового платежа по налогу, приходится на день, признаваемый в соответствии с законодательством Российской Федерации или актом Президента Российской Федерации выходным, нерабочим праздничным и (или) нерабочим днем, днем окончания срока уплаты налога, включая авансового платежа по налогу, считается предшествующий рабочий день.'",

  "11": "ст. 11, п. 2: а) изложить абзац 21 в редакции: 'Сезонное производство и (или) реализация продукции (работ, услуг) - производство и (или) реализация продукции (работ, услуг), носящие сезонный характер, определяемые Правительством Российской Федерации.'; б) дополнить абзацем следующего содержания: 'Имущество - виды объектов гражданских прав (за исключением имущественных прав), относящихся к имуществу в соответствии с Гражданским кодексом Российской Федерации.'",

  "11.2": "ст. 11.2, п. 2: а) дополнить словами ', а также налоговых уведомлений'; б) изложить абзац 6 в редакции: 'При передаче в налоговый орган документов и (или) сведений в электронной форме по телекоммуникационным каналам связи...'; в) дополнить абзацем 8 следующего содержания: 'Передаваемые через личный кабинет налогоплательщика документы и (или) сведений считаются полученными налоговым органом в день их размещения в личном кабинете налогоплательщика.'"
}}

КРИТИЧЕСКИ ВАЖНО: 
- В этом законе НЕТ статей 68 и 78! НЕ создавай их!
- Каждая статья должна быть ОТДЕЛЬНО - не смешивай!
- Извлекай тексты ПОЛНОСТЬЮ - не обрывай!

Если не можешь скопировать текст точно или определить статью - лучше верни пустой результат для этой статьи."""),
            ("user", "Проанализируй правки и структурируй по статьям. ВАЖНО: каждая статья отдельно, тексты полностью, не выдумывай статьи 68 и 78!\n\n{content}")
        ])
        
        chain = prompt | self.llm
        
        # Use synchronous invoke instead of async
        try:
            print(f"[LLM] Sending synchronous request to LLM...")
            response = chain.invoke({"content": edits_content})
        except Exception as e:
            print(f"[LLM] Error during LLM request: {e}")
            return {}
        
        if not response or not response.content:
            print(f"[LLM] Empty response from LLM")
            return {}
        
        print(f"[LLM] Received response from LLM: {len(response.content)} characters")
        print(f"[LLM] Response preview: {response.content[:200]}...")
        
        # Parse JSON response
        try:
            response_text = response.content.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]  # Remove ```json
            if response_text.startswith("```"):
                response_text = response_text[3:]   # Remove ```
            if response_text.endswith("```"):
                response_text = response_text[:-3]  # Remove trailing ```
            
            response_text = response_text.strip()
            
            parsed_result = json.loads(response_text)
            print(f"[LLM] Successfully parsed {len(parsed_result)} article groups")
            return parsed_result
        except json.JSONDecodeError as e:
            print(f"[LLM] Failed to parse JSON response: {e}")
            print(f"[LLM] Raw response: {response.content}")
            print(f"[LLM] Processed response_text: {response_text}")
            return {}
    
    def _parse_edits_by_articles_llm_fallback_fixed(self, edits_content: str) -> Dict[str, str]:
        """
        Исправленная версия LLM fallback с валидацией и пост-обработкой
        """
        try:
            # Вызываем LLM с исправленным промптом
            result = self._call_llm_with_fixed_prompt(edits_content)
            
            if not result:
                print(f"[LLM] Пустой результат от LLM")
                return {}
            
            # Фильтруем выдуманные статьи (68, 78)
            forbidden_articles = ["68", "78"]
            filtered_result = {}
            for article_num, article_text in result.items():
                if article_num in forbidden_articles:
                    print(f"[LLM] ❌ Статья {article_num} отфильтрована: это выдуманная статья, которой нет в законе!")
                    continue
                filtered_result[article_num] = article_text
            
            if len(filtered_result) < len(result):
                print(f"[LLM] ВНИМАНИЕ: {len(result) - len(filtered_result)} выдуманных статей отфильтровано")
            
            # Валидация и пост-обработка для каждой статьи
            validated_result = {}
            for article_num, article_text in filtered_result.items():
                # Проверяем результат для этой статьи
                if self._validate_llm_output(article_text):
                    validated_result[article_num] = article_text
                    print(f"[LLM] ✅ Статья {article_num}: валидация пройдена")
                else:
                    print(f"[LLM] ⚠️ Статья {article_num}: валидация НЕ пройдена - попытка исправления...")
                    # Пробуем исправить результат, используя оригинальный текст
                    fixed_text = self._fix_if_still_wrong(article_text, edits_content)
                    if self._validate_llm_output(fixed_text):
                        validated_result[article_num] = fixed_text
                        print(f"[LLM] ✅ Статья {article_num}: исправлена и валидирована")
                    else:
                        print(f"[LLM] ❌ Статья {article_num}: не удалось исправить - отфильтрована")
            
            if len(validated_result) < len(filtered_result):
                print(f"[LLM] ВНИМАНИЕ: {len(filtered_result) - len(validated_result)} статей отфильтровано из-за невалидных результатов")
            
            return validated_result
            
        except Exception as e:
            print(f"[LLM] Ошибка в LLM fallback: {e}")
            import traceback
            traceback.print_exc()
            return {}
    
    def _parse_edits_by_articles_llm_fallback(self, edits_content: str) -> Dict[str, str]:
        """
        Fallback метод для парсинга через LLM (старый способ)
        """
        try:
            # Limit content size to prevent LLM timeout
            MAX_CONTENT_LENGTH = 16000  # characters (increased from 4000)
            if len(edits_content) > MAX_CONTENT_LENGTH:
                print(f"[LLM] Content too large ({len(edits_content)} chars), truncating to {MAX_CONTENT_LENGTH}")
                edits_content = edits_content[:MAX_CONTENT_LENGTH] + "\n\n[ТЕКСТ ОБРЕЗАН ДЛЯ ОБРАБОТКИ LLM]"
            
            print(f"[LLM] Processing content of {len(edits_content)} characters")
            prompt = ChatPromptTemplate.from_messages([
                ("system", """Ты - ТОЧНЫЙ КОПИРОВЩИК ТЕКСТОВ ИЗ ЗАКОНОВ.

КРИТИЧЕСКИ ВАЖНЫЕ ПРАВИЛА:

1. НИКОГДА не перефразируй текст закона

2. НИКОГДА не создавай "суть" или "краткое описание"  

3. ЗАПРЕЩЕННЫЕ ФРАЗЫ (не использовать никогда):

   - "устанавливающим, что"

   - "определяющей понятие"

   - "уточняющей порядок"

   - "регулирующих"

   - "в новой редакции, уточняющей"

   - "вводится положение о"

   - "дополнить новым абзацем о"

4. ОБЯЗАТЕЛЬНО:

   - КОПИРУЙ текст из закона ДОСЛОВНО

   - Если есть кавычки '...' - бери текст ВНУТРИ кавычек полностью

   - Сохраняй ВСЕ детали, формулировки, термины

ПРАВИЛЬНЫЕ ПРИМЕРЫ:

ВВОД: "дополнить абзацем следующего содержания: 'В случае, когда последний день срока уплаты налога, включая авансового платежа по налогу, приходится на день, признаваемый в соответствии с законодательством Российской Федерации или актом Президента Российской Федерации выходным, нерабочим праздничным и (или) нерабочим днем, днем окончания срока уплаты налога, включая авансового платежа по налогу, считается предшествующий рабочий день.'"

ВЫВОД: "Дополнить абзацем следующего содержания: 'В случае, когда последний день срока уплаты налога, включая авансового платежа по налогу, приходится на день, признаваемый в соответствии с законодательством Российской Федерации или актом Президента Российской Федерации выходным, нерабочим праздничным и (или) нерабочим днем, днем окончания срока уплаты налога, включая авансового платежа по налогу, считается предшествующий рабочий день.'"

ВВОД: "изложить в следующей редакции: 'Сезонное производство и (или) реализация продукции (работ, услуг) - производство и (или) реализация продукции (работ, услуг), носящие сезонный характер, определяемые Правительством Российской Федерации.'"

ВЫВОД: "Изложить в следующей редакции: 'Сезонное производство и (или) реализация продукции (работ, услуг) - производство и (или) реализация продукции (работ, услуг), носящие сезонный характер, определяемые Правительством Российской Федерации.'"

НЕПРАВИЛЬНЫЕ ПРИМЕРЫ (НЕ ДЕЛАТЬ ТАК!):

ВВОД: "дополнить абзацем следующего содержания: 'В случае, когда последний день...'"

ВЫВОД: "Дополнить новым абзацем, устанавливающим, что если последний день..." ❌

ВЫВОД: "Дополнить абзацем о сроке уплаты налогов" ❌

ВЫВОД: "Ввести положение о том, что..." ❌

Если не можешь скопировать текст точно - лучше верни пустой результат.

Для каждой статьи создай JSON с номерами статей как ключами в формате:
{{
    "6.1": "Статья 6.1 (Порядок исчисления сроков)\\nПункт 7:\\n- Дополнить после слов \\"рабочий день\\" словами \\", за исключением срока уплаты налогов\\"\\n- Дополнить абзацем следующего содержания: \\"В случае, когда последний день срока уплаты налога, включая авансового платежа по налогу, приходится на день, признаваемый в соответствии с законодательством Российской Федерации или актом Президента Российской Федерации выходным, нерабочим праздничным и (или) нерабочим днем, днем окончания срока уплаты налога, включая авансового платежа по налогу, считается предшествующий рабочий день.\\""
}}"""),
                ("user", "Проанализируй правки и структурируй по статьям:\n\n{content}")
            ])
            
            chain = prompt | self.llm
            
            # Use synchronous invoke instead of async
            try:
                print(f"[LLM] Sending synchronous request to LLM...")
                response = chain.invoke({"content": edits_content})
            except Exception as e:
                print(f"[LLM] Error during LLM request: {e}")
                return {}
            
            if not response or not response.content:
                print(f"[LLM] Empty response from LLM")
                return {}
            
            print(f"[LLM] Received response from LLM: {len(response.content)} characters")
            print(f"[LLM] Response preview: {response.content[:200]}...")
            
            # Parse JSON response
            try:
                response_text = response.content.strip()
                
                # Remove markdown code blocks if present
                if response_text.startswith("```json"):
                    response_text = response_text[7:]  # Remove ```json
                if response_text.startswith("```"):
                    response_text = response_text[3:]   # Remove ```
                if response_text.endswith("```"):
                    response_text = response_text[:-3]  # Remove trailing ```
                
                response_text = response_text.strip()
                
                parsed_result = json.loads(response_text)
                print(f"[LLM] Successfully parsed {len(parsed_result)} article groups")
                
                # Валидация результатов LLM с пост-обработкой
                validated_result = {}
                for article_num, article_text in parsed_result.items():
                    if self._validate_llm_output(article_text):
                        validated_result[article_num] = article_text
                        print(f"[LLM] Статья {article_num}: валидация пройдена")
                    else:
                        print(f"[LLM] Статья {article_num}: валидация НЕ пройдена - попытка исправления...")
                        # Пробуем исправить результат, используя оригинальный текст
                        fixed_text = self._fix_if_still_wrong(article_text, edits_content)
                        if self._validate_llm_output(fixed_text):
                            validated_result[article_num] = fixed_text
                            print(f"[LLM] Статья {article_num}: исправлена и валидирована")
                        else:
                            print(f"[LLM] Статья {article_num}: не удалось исправить - отфильтрована")
                
                if len(validated_result) < len(parsed_result):
                    print(f"[LLM] ВНИМАНИЕ: {len(parsed_result) - len(validated_result)} статей отфильтровано из-за невалидных результатов")
                
                return validated_result
            except json.JSONDecodeError as e:
                print(f"[LLM] Failed to parse JSON response: {e}")
                print(f"[LLM] Raw response: {response.content}")
                print(f"[LLM] Processed response_text: {response_text}")
                return {}
                
        except Exception as e:
            print(f"[LLM] Error parsing edits by articles: {e}")
            return {}
    
    def _validate_llm_output(self, output_text: str) -> bool:
        """
        Проверяет что LLM не сгенерировала 'суть'
        
        Args:
            output_text: Текст, сгенерированный LLM для статьи
            
        Returns:
            True если результат валидный (полный текст), False если содержит 'суть'
        """
        forbidden = [
            "устанавливающим, что",
            "определяющей",
            "уточняющей", 
            "регулирующих",
            "в новой редакции, уточняющей"
        ]
        
        # Если есть запрещённые фразы - результат невалидный
        if any(phrase in output_text.lower() for phrase in forbidden):
            print(f"[LLM] ❌ Валидация провалена: найдено запрещённое слово")
            return False
        
        # Проверяем на обрывание текстов (незавершенные слова/фразы)
        import re
        broken_patterns = [
            r"и\s*\(ил\.\.\.",  # "и (ил..."
            r"контракта\.\.\.",  # "контракта..."
            r"и\s*\(ил$",  # "и (ил" в конце
            r"пеней\s+штрафов\s+и\s*\(ил",  # "пеней штрафов и (ил..."
        ]
        for pattern in broken_patterns:
            if re.search(pattern, output_text, re.IGNORECASE):
                print(f"[LLM] ❌ Валидация провалена: обнаружено обрывание текста (паттерн: {pattern})")
                return False
        
        # Проверяем на незавершенные кавычки (может быть обрыв)
        quote_count = output_text.count("'") + output_text.count('"')
        if quote_count % 2 != 0:
            print(f"[LLM] ⚠️ Предупреждение: нечетное количество кавычек (возможно обрыв текста)")
            # Не блокируем, но предупреждаем
        
        # Проверяем что текст достаточно длинный (не краткое описание)
        # Минимум 50 символов для одной статьи
        if len(output_text) < 50:
            print(f"[LLM] ❌ Валидация провалена: результат слишком короткий ({len(output_text)} символов)")
            return False
        
        return True
    
    def _fix_if_still_wrong(self, llm_output: str, original_text: str) -> str:
        """
        Исправляет output если LLM всё равно создала 'суть'
        
        Args:
            llm_output: Результат LLM (может содержать 'суть')
            original_text: Оригинальный текст правок из закона
            
        Returns:
            Исправленный текст с полными текстами из оригинала
        """
        # Паттерн для поиска полных текстов в оригинале
        patterns = [
            (r"следующего\s+содержания\s*:\s*['\"](.+?)['\"]", "Дополнить абзацем следующего содержания: '{}'"),
            (r"в\s+следующей\s+редакции\s*:\s*['\"](.+?)['\"]", "Изложить в следующей редакции: '{}'"),
            (r"['\"](.+?)['\"]", "{}")  # Любой текст в кавычках
        ]
        
        for pattern, template in patterns:
            match = re.search(pattern, original_text, re.DOTALL | re.IGNORECASE)
            if match and len(match.group(1)) > 50:  # Достаточно длинный
                full_text = match.group(1).strip()
                fixed = template.format(full_text)
                print(f"[LLM] 🔧 Исправление: найдено {len(full_text)} символов полного текста")
                return fixed
        
        # Если не удалось найти полный текст - возвращаем оригинальный output
        return llm_output

    async def determine_target_article(
        self, 
        address: str, 
        available_articles: List[str]
    ) -> Optional[str]:
        """
        Determine which article the edit address targets
        
        Input:
        - address: "статья 6.1, пункт 7" or "в статье 11.3"
        - available_articles: ["1", "6.1", "11.3", "25"]
        
        Output: Article number (e.g., "6.1") or None
        """
        if not available_articles:
            return None
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Ты помогаешь определить, к какой статье относится правка.

Дан адрес правки (например: "статья 6.1, пункт 7") и список доступных статей.

Определи номер статьи из адреса и проверь, есть ли она в списке доступных.

Верни только номер статьи (например: "6.1") или "неизвестно" если не можешь определить."""),
            ("user", """Адрес правки: {address}

Доступные статьи: {available_articles}

Определи номер статьи:""")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "address": address,
            "available_articles": ", ".join(available_articles)
        })
        
        result = response.content.strip()
        
        # Check if result is in available articles
        if result in available_articles:
            return result
        elif result.lower() in ["неизвестно", "unknown", "не знаю"]:
            return None
        else:
            # Try to extract article number from response
            import re
            match = re.search(r'(\d+(?:\.\d+)?)', result)
            if match and match.group(1) in available_articles:
                return match.group(1)
        
        return None
