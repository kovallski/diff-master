# -*- coding: utf-8 -*-
"""
Улучшенный парсер правок для юридических документов.
Извлекает правки с полными текстами, порядком и метаданными.
"""
import re
import json
from typing import Dict, List, Optional, Any
from datetime import datetime


class EditInstruction:
    """Структурированная инструкция правки"""
    def __init__(self, order_index: int, article_reference: str, change_type: str, 
                 old_text: Optional[str], new_text: str, effective_date: Optional[str],
                 raw_instruction: str, article_number: str, point_number: Optional[str], 
                 subpoint: Optional[str]):
        self.order_index = order_index  # Порядковый номер в законе
        self.article_reference = article_reference  # "п. 7 ст. 6.1 НК РФ"
        self.change_type = change_type  # "дополнение", "изложение", "замена", "исключение"
        self.old_text = old_text  # Полный текст ДО изменений (может быть None для дополнений)
        self.new_text = new_text  # Полный текст ПОСЛЕ изменений
        self.effective_date = effective_date  # Дата вступления в силу из закона
        self.raw_instruction = raw_instruction  # Оригинальный текст инструкции из закона
        self.article_number = article_number  # Номер статьи (например, "6.1")
        self.point_number = point_number  # Номер пункта (например, "7")
        self.subpoint = subpoint  # Подпункт (например, "а)")
    """Структурированная инструкция правки"""
    order_index: int  # Порядковый номер в законе
    article_reference: str  # "п. 7 ст. 6.1 НК РФ"
    change_type: str  # "дополнение", "изложение", "замена", "исключение"
    old_text: Optional[str]  # Полный текст ДО изменений (может быть None для дополнений)
    new_text: str  # Полный текст ПОСЛЕ изменений
    effective_date: Optional[str]  # Дата вступления в силу из закона
    raw_instruction: str  # Оригинальный текст инструкции из закона
    article_number: str  # Номер статьи (например, "6.1")
    point_number: Optional[str]  # Номер пункта (например, "7")
    subpoint: Optional[str]  # Подпункт (например, "а)")


class EditParser:
    """
    Парсер правок из законопроектов.
    Извлекает структурированные инструкции с полными текстами.
    """
    
    def __init__(self):
        # Паттерны для извлечения типов правок с полными текстами
        # Важно: паттерны должны захватывать полные тексты, включая многострочные
        self.change_type_patterns = {
            "дополнение": [
                # Дополнение после слова (контекст "после слова")
                r"после\s+слова\s*['\"]([^'\"]+)['\"]\s+дополнить\s+словами\s*['\"]([^'\"]+)['\"]",
                # Дополнение: "слова X дополнить словами Y" - X это old_text, Y это new_text
                r"слова\s*['\"]([^'\"]+)['\"]\s+дополнить\s+словами\s*['\"]([^'\"]+)['\"]",
                # Дополнение словами (короткий текст в кавычках)
                r"дополнить\s+([^\.]+?)\s+словами?\s*['\"]([^'\"]+)['\"]",
                # Дополнение абзацем следующего содержания (текст после фразы, может быть в кавычках)
                # УЛУЧШЕНО: используем более жадный паттерн для длинных текстов (захватывает до конца строки)
                r"дополнить\s+([^\.]+?)\s+абзацем\s+следующего\s+содержания\s*:\s*['\"](.+?)['\"]\s*$",
                r"дополнить\s+([^\.]+?)\s+новым\s+абзацем\s+следующего\s+содержания\s*:\s*['\"](.+?)['\"]\s*$",
                # Старые паттерны для совместимости (могут не захватить очень длинные тексты)
                r"дополнить\s+([^\.]+?)\s+абзацем\s+следующего\s+содержания\s*:\s*['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
                r"дополнить\s+([^\.]+?)\s+новым\s+абзацем\s+следующего\s+содержания\s*:\s*['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
                # Дополнение абзацем с полным текстом (может быть многострочным)
                r"дополнить\s+([^\.]+?)\s+абзацем\s*:\s*['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
                r"дополнить\s+([^\.]+?)\s+новым\s+абзацем\s*:\s*['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
                # Дополнение с текстом после двоеточия (полный текст может быть без кавычек)
                r"дополнить\s+([^\.]+?)\s*:\s*['\"]([^'\"]+(?:[^\.]+)?)['\"]",
            ],
            "изложение": [
                # Изложение в редакции с полным текстом (может быть без указания что изложить)
                r"изложить\s+в\s+следующей\s+редакции\s*:\s*['\"](.+?)['\"]",
                r"изложить\s+в\s+новой\s+редакции\s*:\s*['\"](.+?)['\"]",
                r"изложить\s+в\s+редакции\s*:\s*['\"](.+?)['\"]",
                # Изложение с указанием что изложить
                r"изложить\s+([^\.]+?)\s+в\s+следующей\s+редакции\s*:\s*['\"](.+?)['\"]",
                r"изложить\s+([^\.]+?)\s+в\s+новой\s+редакции\s*:\s*['\"](.+?)['\"]",
                r"изложить\s+([^\.]+?)\s+в\s+редакции\s*:\s*['\"](.+?)['\"]",
                # Старые паттерны для совместимости
                r"изложить\s+([^\.]+?)\s+в\s+редакции\s*:\s*['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
                r"изложить\s+([^\.]+?)\s*:\s*['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
            ],
            "замена": [
                # Замена слова словом (единственное число)
                r"слово\s*['\"]([^'\"]+)['\"]\s+заменить\s+словом\s*['\"]([^'\"]+)['\"]",
                # Замена слов на слова (множественное число)
                r"заменить\s+слова?\s*['\"]([^'\"]+)['\"]\s+на\s+['\"]([^'\"]+)['\"]",
                r"заменить\s+([^\.]+?)\s+словами?\s*['\"]([^'\"]+)['\"]",
                # Замена с полными текстами
                r"заменить\s+['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]\s+на\s+['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
            ],
            "исключение": [
                # Исключение слов (слова в начале)
                r"слова?\s*['\"]([^'\"]+)['\"]\s+исключить",
                # Исключение (исключить в начале)
                r"исключить\s+([^\.]+)",
                r"исключить\s+слова?\s*['\"]([^'\"]+)['\"]",
            ],
            "утратившим силу": [
                r"признать\s+([^\.]+?)\s+утративш(?:ей|им)\s+силу",
                r"признать\s+утративш(?:ей|им)\s+силу\s+([^\.]+)",
                r"([^\.]+?)\s+признать\s+утративш(?:ей|им)\s+силу",
            ]
        }
        
        # Паттерны для извлечения даты вступления в силу
        self.date_patterns = [
            r"вступает\s+в\s+силу\s+с\s+(\d{1,2}[\./]\d{1,2}[\./]\d{4})",
            r"вступает\s+в\s+силу\s+(\d{1,2}[\./]\d{1,2}[\./]\d{4})",
            r"дата\s+вступления\s+в\s+силу[:\s]+(\d{1,2}[\./]\d{1,2}[\./]\d{4})",
            r"(\d{1,2}[\./]\d{1,2}[\./]\d{4})\s+года?",
        ]
    
    def parse_edits_from_text(self, text: str) -> List[EditInstruction]:
        """
        Парсит текст законопроекта и извлекает структурированные инструкции правок.
        
        Args:
            text: Текст законопроекта с правками
            
        Returns:
            Список структурированных инструкций правок
        """
        instructions = []
        
        # Разбиваем текст на статьи
        articles = self._split_by_articles(text)
        
        order_counter = 1
        
        for article_num, article_content in articles.items():
            if article_num == "unknown":
                continue
            
            # Извлекаем правки из статьи
            article_edits = self._extract_edits_from_article(article_num, article_content, order_counter)
            instructions.extend(article_edits)
            order_counter += len(article_edits)
        
        return instructions
    
    def _split_by_articles(self, text: str) -> Dict[str, str]:
        """Разбивает текст по статьям"""
        articles = {}
        
        # Паттерн для поиска статей (улучшен: ищет и "Статья X" и "статьи X")
        article_pattern = re.compile(
            r'(?:Статья|статьи)\s+(\d+(?:\.\d+)?)\.?\s*(.*?)(?=(?:Статья|статьи)\s+\d+|$)',
            re.IGNORECASE | re.DOTALL
        )
        
        matches = list(article_pattern.finditer(text))
        
        if not matches:
            # Если не найдено явных упоминаний "Статья", ищем формат "в пункте X статьи Y"
            # Извлекаем номер статьи из текста
            article_from_text = re.search(r'статьи\s+(\d+(?:\.\d+)?)', text, re.IGNORECASE)
            if article_from_text:
                article_num = article_from_text.group(1)
                articles[article_num] = text
                return articles
            articles["unknown"] = text
            return articles
        
        for i, match in enumerate(matches):
            article_num = match.group(1)
            start_pos = match.start()
            end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            article_content = text[start_pos:end_pos].strip()
            articles[article_num] = article_content
        
        return articles
    
    def _extract_edits_from_article(
        self, 
        article_num: str, 
        article_content: str, 
        start_order: int
    ) -> List[EditInstruction]:
        """Извлекает правки из текста статьи"""
        instructions = []
        order_counter = start_order
        
        # Ищем упоминания пунктов
        point_pattern = re.compile(
            r'(?:в\s+)?пункте\s+(\d+)\s+статьи\s+' + re.escape(article_num) + r'[:\s]+(.*?)(?=пункте\s+\d+|Статья\s+\d+|$)',
            re.IGNORECASE | re.DOTALL
        )
        
        point_matches = list(point_pattern.finditer(article_content))
        
        if not point_matches:
            # Если нет явных упоминаний пунктов, ищем подпункты напрямую
            subpoint_pattern = re.compile(
                r'([а-я])\)\s+(.*?)(?=[а-я]\)\s+|пункте\s+\d+|Статья\s+\d+|$)',
                re.IGNORECASE | re.DOTALL
            )
            subpoint_matches = list(subpoint_pattern.finditer(article_content))
            
            for match in subpoint_matches:
                subpoint = match.group(1)
                instruction_text = match.group(2).strip()
                
                edit = self._parse_instruction(
                    article_num=article_num,
                    point_number=None,
                    subpoint=subpoint,
                    instruction_text=instruction_text,
                    order_index=order_counter
                )
                if edit:
                    instructions.append(edit)
                    order_counter += 1
        else:
            # Обрабатываем каждый пункт
            for point_match in point_matches:
                point_num = point_match.group(1)
                point_content = point_match.group(2)
                
                # Ищем подпункты в пункте
                subpoint_pattern = re.compile(
                    r'([а-я])\)\s+(.*?)(?=[а-я]\)\s+|$)',
                    re.IGNORECASE | re.DOTALL
                )
                subpoint_matches = list(subpoint_pattern.finditer(point_content))
                
                if subpoint_matches:
                    for subpoint_match in subpoint_matches:
                        subpoint = subpoint_match.group(1)
                        instruction_text = subpoint_match.group(2).strip()
                        
                        edit = self._parse_instruction(
                            article_num=article_num,
                            point_number=point_num,
                            subpoint=subpoint,
                            instruction_text=instruction_text,
                            order_index=order_counter
                        )
                        if edit:
                            instructions.append(edit)
                            order_counter += 1
                else:
                    # Если нет подпунктов, обрабатываем весь пункт как одну правку
                    edit = self._parse_instruction(
                        article_num=article_num,
                        point_number=point_num,
                        subpoint=None,
                        instruction_text=point_content.strip(),
                        order_index=order_counter
                    )
                    if edit:
                        instructions.append(edit)
                        order_counter += 1
        
        return instructions
    
    def _parse_instruction(
        self,
        article_num: str,
        point_number: Optional[str],
        subpoint: Optional[str],
        instruction_text: str,
        order_index: int
    ) -> Optional[EditInstruction]:
        """Парсит одну инструкцию правки с извлечением полных текстов"""
        
        # Определяем тип правки и извлекаем тексты
        change_type = None
        old_text = None
        new_text = None
        
        # КРИТИЧЕСКИ ВАЖНО: ПЕРВЫМ делом проверяем "следующего содержания" и "в редакции"
        # Это нужно сделать ДО проверки паттернов, чтобы не захватить краткое описание
        # ========== ИСПРАВЛЕНИЕ 1: "СЛЕДУЮЩЕГО СОДЕРЖАНИЯ" ==========
        if "следующего содержания" in instruction_text.lower():
            match = re.search(
                r"следующего\s+содержания\s*:\s*['\"](.+?)['\"]",
                instruction_text, 
                re.DOTALL | re.IGNORECASE
            )
            if match and len(match.group(1).strip()) > 50:
                extracted_text = match.group(1).strip()
                # Формируем article_reference
                article_ref_parts = []
                if point_number:
                    article_ref_parts.append(f"п. {point_number}")
                if subpoint:
                    article_ref_parts.append(f"подп. {subpoint})")
                article_ref_parts.append(f"ст. {article_num} НК РФ")
                article_reference = " ".join(article_ref_parts)
                
                # Извлекаем дату вступления в силу
                effective_date = self._extract_effective_date(instruction_text)
                
                return EditInstruction(
                    order_index=order_index,
                    article_reference=article_reference,
                    change_type="дополнение",
                    old_text=None,
                    new_text=extracted_text,  # ← ПОЛНЫЙ ТЕКСТ
                    effective_date=effective_date,
                    raw_instruction=instruction_text,
                    article_number=article_num,
                    point_number=point_number,
                    subpoint=subpoint
                )
        
        # ========== ИСПРАВЛЕНИЕ 2: "В СЛЕДУЮЩЕЙ РЕДАКЦИИ" ==========
        if "в следующей редакции" in instruction_text.lower():
            match = re.search(
                r"в\s+следующей\s+редакции\s*:\s*['\"](.+?)['\"]",
                instruction_text,
                re.DOTALL | re.IGNORECASE  
            )
            if match and len(match.group(1).strip()) > 50:
                extracted_text = match.group(1).strip()
                # Формируем article_reference
                article_ref_parts = []
                if point_number:
                    article_ref_parts.append(f"п. {point_number}")
                if subpoint:
                    article_ref_parts.append(f"подп. {subpoint})")
                article_ref_parts.append(f"ст. {article_num} НК РФ")
                article_reference = " ".join(article_ref_parts)
                
                # Извлекаем дату вступления в силу
                effective_date = self._extract_effective_date(instruction_text)
                
                return EditInstruction(
                    order_index=order_index,
                    article_reference=article_reference,
                    change_type="изложение",
                    old_text=None, 
                    new_text=extracted_text,  # ← ПОЛНЫЙ ТЕКСТ
                    effective_date=effective_date,
                    raw_instruction=instruction_text,
                    article_number=article_num,
                    point_number=point_number,
                    subpoint=subpoint
                )
        
        # ========== ИСПРАВЛЕНИЕ 2.1: "ИЗЛОЖИТЬ В РЕДАКЦИИ" (простой случай) ==========
        if "изложить" in instruction_text.lower() and "в редакции" in instruction_text.lower() and "в следующей редакции" not in instruction_text.lower():
            match = re.search(
                r"изложить\s+в\s+редакции\s*:\s*['\"](.+?)['\"]",
                instruction_text,
                re.IGNORECASE | re.DOTALL
            )
            if match:
                extracted_text = match.group(1).strip()
                # Формируем article_reference
                article_ref_parts = []
                if point_number:
                    article_ref_parts.append(f"п. {point_number}")
                if subpoint:
                    article_ref_parts.append(f"подп. {subpoint})")
                article_ref_parts.append(f"ст. {article_num} НК РФ")
                article_reference = " ".join(article_ref_parts)
                
                # Извлекаем дату вступления в силу
                effective_date = self._extract_effective_date(instruction_text)
                
                return EditInstruction(
                    order_index=order_index,
                    article_reference=article_reference,
                    change_type="изложение",
                    old_text=None,
                    new_text=extracted_text,  # ← ПОЛНЫЙ ТЕКСТ
                    effective_date=effective_date,
                    raw_instruction=instruction_text,
                    article_number=article_num,
                    point_number=point_number,
                    subpoint=subpoint
                )
        
        # ========== СТАРАЯ РАБОЧАЯ ЛОГИКА (НЕ МЕНЯТЬ!) ==========
        # Простая логика с паттернами - работает для всех типов правок
        
        # Проверяем каждый тип правки
        if not change_type:
            for change_type_name, patterns in self.change_type_patterns.items():
                for pattern in patterns:
                    # Используем DOTALL для захвата многострочных текстов
                    match = re.search(pattern, instruction_text, re.IGNORECASE | re.DOTALL)
                    if match:
                        change_type = change_type_name
                        
                        if change_type_name == "дополнение":
                            # Для дополнения: old_text может быть None, new_text - добавляемый текст
                            if match and len(match.groups()) >= 2:
                                # Проверяем, является ли это паттерном "слова X дополнить словами Y"
                                if "слова" in instruction_text.lower() and "дополнить словами" in instruction_text.lower():
                                    # Это паттерн "слова X дополнить словами Y"
                                    old_text = match.group(1).strip() if match.group(1) else None
                                    if not new_text:
                                        new_text = match.group(2).strip() if match.group(2) else None
                                else:
                                    # Обычный паттерн: group(1) - контекст, group(2) - new_text
                                    old_text = match.group(1).strip() if match.group(1) else None
                                    if not new_text:
                                        new_text = match.group(2).strip() if match.group(2) else None
                            elif match and len(match.groups()) == 1:
                                if not new_text:
                                    new_text = match.group(1).strip() if match.group(1) else None
                    
                    elif change_type_name == "изложение":
                        # Для изложения: old_text - что изложить, new_text - новая редакция
                        if match:
                            if len(match.groups()) >= 2:
                                old_text = match.group(1).strip()
                                if not new_text:
                                    new_text = match.group(2).strip()
                            elif len(match.groups()) == 1:
                                # Паттерн без указания что изложить (только текст)
                                if not new_text:
                                    new_text = match.group(1).strip()
                    
                    elif change_type_name == "замена":
                        # Для замены: old_text - что заменить, new_text - на что заменить
                        if match and len(match.groups()) >= 2:
                            old_text = match.group(1).strip()
                            new_text = match.group(2).strip()
                    
                    elif change_type_name == "исключение":
                        # Для исключения: old_text - что исключить, new_text - None
                        old_text = match.group(1).strip() if match and match.groups() else None
                        new_text = None
                    
                    # Если нашли тип, выходим из циклов
                    if change_type:
                        # Для изложения и дополнения нужен new_text, для остальных - не обязательно
                        if change_type_name in ["исключение", "утратившим силу"]:
                            break
                        elif new_text:
                            break
                
                if change_type:
                    if change_type_name in ["исключение", "утратившим силу"]:
                        break
                    elif new_text:
                        break
        
        # Если не удалось определить тип, используем простую эвристику
        if not change_type:
            instruction_lower = instruction_text.lower()
            if "дополнить" in instruction_lower:
                change_type = "дополнение"
                # Сначала пытаемся извлечь текст после "следующего содержания"
                if "следующего содержания" in instruction_lower:
                    content_match = re.search(
                        r"следующего\s+содержания\s*:\s*(.+)$",
                        instruction_text,
                        re.IGNORECASE | re.DOTALL
                    )
                    if content_match:
                        potential_text = content_match.group(1).strip()
                        potential_text = re.sub(r"^['\"]|['\"]$", "", potential_text).strip()
                        if len(potential_text) > 20:
                            new_text = potential_text
                
                # Если не нашли, пытаемся извлечь полный текст из кавычек
                if not new_text:
                    text_match = re.search(
                        r"['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
                        instruction_text,
                        re.DOTALL
                    )
                    if text_match:
                        new_text = text_match.group(1).strip()
            elif "изложить" in instruction_lower:
                change_type = "изложение"
                # Пытаемся извлечь полный текст новой редакции
                if not new_text:
                    # Сначала пробуем паттерн "изложить в редакции: 'текст'"
                    text_match = re.search(
                        r"изложить\s+(?:в\s+(?:новой\s+|следующей\s+)?редакции\s*:\s*)?['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
                        instruction_text,
                        re.IGNORECASE | re.DOTALL
                    )
                    if text_match:
                        new_text = text_match.group(1).strip()
                    else:
                        # Fallback: ищем любой текст в кавычках
                        text_match = re.search(
                            r"['\"]([^'\"]+(?:\s+[^'\"]+)*)['\"]",
                            instruction_text,
                            re.DOTALL
                        )
                        if text_match:
                            new_text = text_match.group(1).strip()
            elif "заменить" in instruction_lower:
                change_type = "замена"
                # Пытаемся извлечь оба текста
                matches = list(re.finditer(
                    r"['\"]([^'\"]+)['\"]",
                    instruction_text
                ))
                if len(matches) >= 2:
                    old_text = matches[0].group(1).strip()
                    new_text = matches[1].group(1).strip()
            elif "исключить" in instruction_lower:
                change_type = "исключение"
            elif "признать" in instruction_lower and "утративш" in instruction_lower:
                change_type = "утратившим силу"
                # Извлекаем что признать утратившим силу
                utrat_match = re.search(
                    r"([^\.]+?)\s+признать\s+утративш(?:ей|им)\s+силу|признать\s+([^\.]+?)\s+утративш(?:ей|им)\s+силу",
                    instruction_text,
                    re.IGNORECASE
                )
                if utrat_match:
                    old_text = (utrat_match.group(1) or utrat_match.group(2)).strip() if utrat_match.groups() else None
            else:
                change_type = "изменение"
        
        # Извлекаем дату вступления в силу
        try:
            effective_date = self._extract_effective_date(instruction_text)
        except Exception as e:
            print(f"[Parser] Ошибка извлечения даты: {e}")
            effective_date = None
        
        # Формируем article_reference
        try:
            article_ref_parts = []
            if point_number:
                article_ref_parts.append(f"п. {point_number}")
            if subpoint:
                article_ref_parts.append(f"подп. {subpoint})")
            article_ref_parts.append(f"ст. {article_num} НК РФ")
            article_reference = " ".join(article_ref_parts)
        except Exception as e:
            print(f"[Parser] Ошибка формирования article_reference: {e}")
            article_reference = f"ст. {article_num} НК РФ"
        
        # Не возвращаем EditInstruction если тип "изменение" и нет текста
        # Это предотвращает создание лишних правок
        if change_type == "изменение" and not new_text:
            return None
        
        return EditInstruction(
            order_index=order_index,
            article_reference=article_reference,
            change_type=change_type,
            old_text=old_text,
            new_text=new_text or "",
            effective_date=effective_date,
            raw_instruction=instruction_text,
            article_number=article_num,
            point_number=point_number,
            subpoint=subpoint
        )
    
    def _extract_effective_date(self, text: str) -> Optional[str]:
        """Извлекает дату вступления в силу из текста"""
        for pattern in self.date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return None
    
    def format_instruction_text(self, edit: EditInstruction) -> str:
        """
        Форматирует инструкцию для LLM с полными текстами.
        Использует ПОЛНЫЕ ТЕКСТЫ из закона, а не их краткое описание.
        
        КРИТИЧЕСКИ ВАЖНО: Инструкция должна содержать ПОЛНЫЙ ТЕКСТ новой редакции,
        а не краткое описание типа "устанавливающим, что если последний день...".
        
        Args:
            edit: Структурированная инструкция правки
            
        Returns:
            Отформатированная инструкция для LLM с полными текстами
        """
        # КРИТИЧЕСКИ ВАЖНО: Всегда пытаемся извлечь полный текст из raw_instruction,
        # даже если edit.new_text уже заполнен, так как он может содержать краткое описание
        full_new_text = edit.new_text
        
        # КРИТИЧЕСКИ ВАЖНО: ВСЕГДА проверяем raw_instruction для извлечения полного текста
        # Это должно быть сделано ПЕРВЫМ, так как edit.new_text может содержать краткое описание
        # НЕ ЗАВИСИМО от длины edit.new_text - всегда проверяем raw_instruction!
        if edit.raw_instruction:
            # Для "следующего содержания" - ВСЕГДА извлекаем весь текст после этой фразы до конца
            # Это приоритетная проверка, независимо от того, что в edit.new_text
            if "следующего содержания" in edit.raw_instruction.lower():
                content_match = re.search(
                    r"следующего\s+содержания\s*:\s*(.+)$",
                    edit.raw_instruction,
                    re.IGNORECASE | re.DOTALL
                )
                if content_match:
                    potential_text = content_match.group(1).strip()
                    # Убираем только внешние кавычки
                    if (potential_text.startswith("'") and potential_text.endswith("'")) or \
                       (potential_text.startswith('"') and potential_text.endswith('"')):
                        potential_text = potential_text[1:-1].strip()
                    potential_text = re.sub(r'^\s+|\s+$', '', potential_text, flags=re.MULTILINE)
                    # ВСЕГДА используем этот текст, если он достаточно длинный (полный текст)
                    if len(potential_text) > 50:
                        full_new_text = potential_text
                        print(f"[format_instruction] ✓ Извлечен полный текст из 'следующего содержания': {len(full_new_text)} символов")
            
            # Для "в редакции" - ВСЕГДА извлекаем весь текст после этой фразы до конца
            # Это приоритетная проверка, независимо от того, что в edit.new_text
            elif "в редакции" in edit.raw_instruction.lower() or "в следующей редакции" in edit.raw_instruction.lower():
                editoria_match = re.search(
                    r"в\s+(?:новой\s+|следующей\s+)?редакции\s*:\s*(.+)$",
                    edit.raw_instruction,
                    re.IGNORECASE | re.DOTALL
                )
                if editoria_match:
                    potential_text = editoria_match.group(1).strip()
                    if (potential_text.startswith("'") and potential_text.endswith("'")) or \
                       (potential_text.startswith('"') and potential_text.endswith('"')):
                        potential_text = potential_text[1:-1].strip()
                    potential_text = re.sub(r'^\s+|\s+$', '', potential_text, flags=re.MULTILINE)
                    # ВСЕГДА используем этот текст, если он достаточно длинный (полный текст)
                    if len(potential_text) > 50:
                        full_new_text = potential_text
                        print(f"[format_instruction] ✓ Извлечен полный текст из 'в редакции': {len(full_new_text)} символов")
            
            # Если еще не нашли полный текст, ищем самый длинный текст в кавычках
            # Это fallback для других случаев
            if not full_new_text or len(full_new_text) < 100:
                quote_matches = list(re.finditer(
                    r"['\"](.{100,})['\"]",  # Минимум 100 символов (полный текст)
                    edit.raw_instruction,
                    re.DOTALL
                ))
                if quote_matches:
                    longest_quoted = max(quote_matches, key=lambda m: len(m.group(1)))
                    longest_text = longest_quoted.group(1).strip()
                    # Если найденный текст длиннее текущего new_text, используем его
                    if not full_new_text or len(longest_text) > len(full_new_text) * 1.2:
                        full_new_text = longest_text
                        print(f"[format_instruction] Найден более длинный текст в кавычках: {len(longest_text)} символов")
        
        # Если new_text короткий или отсутствует, пытаемся извлечь полный текст из raw_instruction
        # УЛУЧШЕНО: увеличиваем порог до 100 символов для длинных текстов
        if not full_new_text or len(full_new_text) < 100:
            # Ищем полный текст в кавычках в raw_instruction (длинный текст)
            # Используем более жадный паттерн для захвата длинных текстов
            quote_matches = list(re.finditer(
                r"['\"](.{100,})['\"]",  # Минимум 100 символов (полный текст)
                edit.raw_instruction,
                re.DOTALL
            ))
            if quote_matches:
                # Берем самый длинный текст (это скорее всего полный текст)
                longest_match = max(quote_matches, key=lambda m: len(m.group(1)))
                full_new_text = longest_match.group(1).strip()
        
        # Если все еще нет полного текста, пытаемся извлечь текст после двоеточия
        # УЛУЧШЕНО: увеличиваем порог до 100 символов для длинных текстов
        if not full_new_text or len(full_new_text) < 100:
            # Пытаемся извлечь текст после двоеточия (может быть без кавычек)
            colon_match = re.search(r":\s*(.+)$", edit.raw_instruction, re.DOTALL)
            if colon_match:
                potential_text = colon_match.group(1).strip()
                # Убираем только внешние кавычки (сохраняем вложенные)
                if (potential_text.startswith("'") and potential_text.endswith("'")) or \
                   (potential_text.startswith('"') and potential_text.endswith('"')):
                    potential_text = potential_text[1:-1].strip()
                # Убираем лишние пробелы в начале/конце, но сохраняем структуру
                potential_text = re.sub(r'^\s+|\s+$', '', potential_text, flags=re.MULTILINE)
                if len(potential_text) > 50:  # Если текст достаточно длинный
                    full_new_text = potential_text
        
        # Форматируем инструкцию с полными текстами
        # ВАЖНО: Используем полные тексты, а не описания
        if edit.change_type == "замена":
            if edit.old_text and full_new_text:
                return f"Заменить '{edit.old_text}' на '{full_new_text}'"
            else:
                # Fallback: используем raw_instruction
                return edit.raw_instruction
        elif edit.change_type == "дополнение":
            # КРИТИЧЕСКИ ВАЖНО: Проверяем, содержит ли full_new_text краткое описание
            # Если содержит слова-индикаторы краткого описания, пытаемся извлечь полный текст из raw_instruction
            summary_indicators = ["устанавливающим", "определяющим", "уточняющей", "о сроке", "кратко"]
            is_summary = any(indicator in (full_new_text or "").lower() for indicator in summary_indicators)
            
            # ВСЕГДА проверяем raw_instruction для "следующего содержания", даже если new_text не содержит индикаторы
            # Это нужно, потому что new_text может быть кратким описанием без явных индикаторов
            if edit.raw_instruction and "следующего содержания" in edit.raw_instruction.lower():
                content_match = re.search(
                    r"следующего\s+содержания\s*:\s*(.+)$",
                    edit.raw_instruction,
                    re.IGNORECASE | re.DOTALL
                )
                if content_match:
                    potential_text = content_match.group(1).strip()
                    if (potential_text.startswith("'") and potential_text.endswith("'")) or \
                       (potential_text.startswith('"') and potential_text.endswith('"')):
                        potential_text = potential_text[1:-1].strip()
                    potential_text = re.sub(r'^\s+|\s+$', '', potential_text, flags=re.MULTILINE)
                    # Если найденный текст длиннее текущего new_text, используем его
                    if len(potential_text) > 100 and (not full_new_text or len(potential_text) > len(full_new_text) * 1.2):
                        full_new_text = potential_text
                        print(f"[format_instruction] ✓ Извлечен полный текст из 'следующего содержания': {len(full_new_text)} символов")
            
            # Дополнительная проверка: если new_text содержит краткое описание, пытаемся найти полный текст
            if is_summary and edit.raw_instruction and not full_new_text or len(full_new_text or "") < 200:
                # Ищем самый длинный текст в кавычках в raw_instruction
                quote_matches = list(re.finditer(
                    r"['\"](.{150,})['\"]",  # Минимум 150 символов (полный текст)
                    edit.raw_instruction,
                    re.DOTALL
                ))
                if quote_matches:
                    longest_quoted = max(quote_matches, key=lambda m: len(m.group(1)))
                    longest_text = longest_quoted.group(1).strip()
                    # Если найденный текст значительно длиннее текущего, используем его
                    if len(longest_text) > len(full_new_text or "") * 1.5:
                        full_new_text = longest_text
                        print(f"[format_instruction] ✓ Заменено краткое описание на полный текст из кавычек: {len(full_new_text)} символов")
            
            if full_new_text and len(full_new_text) > 50:
                # Если это дополнение новым абзацем - используем полный текст
                if "следующего содержания" in edit.raw_instruction.lower():
                    # Используем правильный формат для "следующего содержания"
                    return f"Дополнить абзацем следующего содержания: '{full_new_text}'"
                elif "новым абзацем" in edit.raw_instruction.lower() or "абзацем" in edit.raw_instruction.lower():
                    return f"Дополнить новым абзацем: '{full_new_text}'"
                else:
                    # Дополнение словами - используем полный текст
                    return f"Дополнить словами '{full_new_text}'"
            elif edit.old_text and full_new_text:
                return f"Дополнить {edit.old_text} словами '{full_new_text}'"
            else:
                # Fallback: используем raw_instruction
                return edit.raw_instruction
        elif edit.change_type == "изложение":
            # КРИТИЧЕСКИ ВАЖНО: Проверяем, содержит ли full_new_text краткое описание
            summary_indicators = ["уточняющей", "устанавливающей", "определяющей", "о сроке", "кратко"]
            is_summary = any(indicator in (full_new_text or "").lower() for indicator in summary_indicators)
            
            # ВСЕГДА проверяем raw_instruction для "в редакции", даже если new_text не содержит индикаторы
            if edit.raw_instruction and ("в редакции" in edit.raw_instruction.lower() or "в следующей редакции" in edit.raw_instruction.lower()):
                editoria_match = re.search(
                    r"в\s+(?:новой\s+|следующей\s+)?редакции\s*:\s*(.+)$",
                    edit.raw_instruction,
                    re.IGNORECASE | re.DOTALL
                )
                if editoria_match:
                    potential_text = editoria_match.group(1).strip()
                    if (potential_text.startswith("'") and potential_text.endswith("'")) or \
                       (potential_text.startswith('"') and potential_text.endswith('"')):
                        potential_text = potential_text[1:-1].strip()
                    potential_text = re.sub(r'^\s+|\s+$', '', potential_text, flags=re.MULTILINE)
                    # Если найденный текст длиннее текущего new_text, используем его
                    if len(potential_text) > 100 and (not full_new_text or len(potential_text) > len(full_new_text) * 1.2):
                        full_new_text = potential_text
                        print(f"[format_instruction] ✓ Извлечен полный текст из 'в редакции': {len(full_new_text)} символов")
            
            # Дополнительная проверка: если new_text содержит краткое описание, пытаемся найти полный текст
            if is_summary and edit.raw_instruction and (not full_new_text or len(full_new_text or "") < 200):
                # Ищем самый длинный текст в кавычках в raw_instruction
                quote_matches = list(re.finditer(
                    r"['\"](.{150,})['\"]",  # Минимум 150 символов (полный текст)
                    edit.raw_instruction,
                    re.DOTALL
                ))
                if quote_matches:
                    longest_quoted = max(quote_matches, key=lambda m: len(m.group(1)))
                    longest_text = longest_quoted.group(1).strip()
                    # Если найденный текст значительно длиннее текущего, используем его
                    if len(longest_text) > len(full_new_text or "") * 1.5:
                        full_new_text = longest_text
                        print(f"[format_instruction] ✓ Заменено краткое описание на полный текст для изложения: {len(full_new_text)} символов")
            
            if full_new_text and len(full_new_text) > 50:
                # Изложение в редакции - используем полный текст новой редакции
                if "в следующей редакции" in edit.raw_instruction.lower():
                    return f"Изложить в следующей редакции: '{full_new_text}'"
                else:
                    return f"Изложить в редакции: '{full_new_text}'"
            else:
                # Fallback: используем raw_instruction
                return edit.raw_instruction
        elif edit.change_type == "исключение":
            if edit.old_text:
                return f"Исключить '{edit.old_text}'"
            else:
                return edit.raw_instruction
        elif edit.change_type == "утратившим силу":
            if edit.old_text:
                return f"Признать утратившим силу '{edit.old_text}'"
            else:
                return edit.raw_instruction
        else:
            # Fallback: используем raw_instruction
            return edit.raw_instruction




