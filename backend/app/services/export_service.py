# -*- coding: utf-8 -*-
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
from typing import Optional, List
import io
from docx import Document
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
import uuid
import re

from models.document import (
    Snapshot, ArticleVersion, PatchedFragment, TaxUnit, Article, EditTarget, WorkspaceFile, ChangeType
)


class ExportService:
    """
    FR-8, FR-9: Export service for text and Excel reports
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def export_changes_only_text(self, snapshot_id: int) -> str:
        """
        Экспортирует ТОЛЬКО измененные фрагменты в текстовом формате
        """
        # Проверяем, что snapshot существует
        result = await self.session.execute(
            select(Snapshot).where(Snapshot.id == snapshot_id)
        )
        snapshot = result.scalar_one_or_none()
        if not snapshot:
            return "Snapshot not found"
        
        # Получаем article_ids из ArticleVersion для этого snapshot
        result = await self.session.execute(
            select(ArticleVersion.article_id).where(ArticleVersion.snapshot_id == snapshot_id)
        )
        article_ids = [row[0] for row in result]
        
        # Получаем измененные фрагменты для этих статей
        if article_ids:
            result = await self.session.execute(
                select(PatchedFragment)
                .options(selectinload(PatchedFragment.article))
                .join(Article, PatchedFragment.article_id == Article.id, isouter=True)
                .where(PatchedFragment.article_id.in_(article_ids))
                .order_by(Article.article_number.nulls_last(), PatchedFragment.id)
            )
            fragments = result.scalars().all()
        else:
            # Если нет ArticleVersion, используем user_id из snapshot
            result = await self.session.execute(
                select(PatchedFragment)
                .options(selectinload(PatchedFragment.article))
                .join(Article, PatchedFragment.article_id == Article.id, isouter=True)
                .where(PatchedFragment.user_id == snapshot.user_id)
                .order_by(Article.article_number.nulls_last(), PatchedFragment.id)
            )
            fragments = result.scalars().all()
        
        if not fragments:
            return "Нет изменений для экспорта"
        
        # Группируем по статьям
        articles_dict = {}
        for frag in fragments:
            article = frag.article
            article_num = article.article_number if article else "Unknown"
            if article_num not in articles_dict:
                articles_dict[article_num] = []
            articles_dict[article_num].append(frag)
        
        # Формируем текст
        text_parts = []
        for article_num, frags in sorted(articles_dict.items()):
            text_parts.append(f"\n{'='*80}\n")
            text_parts.append(f"СТАТЬЯ {article_num}\n")
            text_parts.append(f"{'-'*80}\n")
            
            for i, frag in enumerate(frags, 1):
                # Проверяем реально ли есть изменения
                if not self._has_real_changes(frag):
                    continue
                    
                text_parts.append(f"Изменение #{i} (Тип: {frag.change_type})\n")
                text_parts.append(f"БЫЛО:\n{frag.before_text or '(пусто)'}\n\n")
                text_parts.append(f"СТАЛО:\n{frag.after_text or '(пусто)'}\n")
                text_parts.append(f"{'-'*40}\n")
        
        return ''.join(text_parts) if text_parts else "Нет изменений для экспорта"

    async def export_changes_excel(self, snapshot_id: int, user_id: Optional[uuid.UUID] = None) -> bytes:
        """
        Экспортирует ТОЛЬКО измененные фрагменты в Excel
        Формат как в таблице сравнения
        
        Примечание: PatchedFragment не имеет прямой связи со Snapshot.
        Для snapshot_id получаем фрагменты через ArticleVersion -> Article -> PatchedFragment
        или просто по user_id (если snapshot принадлежит пользователю)
        """
        # Проверяем, что snapshot существует
        result = await self.session.execute(
            select(Snapshot).where(Snapshot.id == snapshot_id)
        )
        snapshot = result.scalar_one_or_none()
        if not snapshot:
            raise ValueError(f"Snapshot {snapshot_id} not found")
        
        # Получаем article_ids из ArticleVersion для этого snapshot
        result = await self.session.execute(
            select(ArticleVersion.article_id).where(ArticleVersion.snapshot_id == snapshot_id)
        )
        article_ids = [row[0] for row in result]
        
        # Получаем фрагменты для этих статей
        if article_ids:
            result = await self.session.execute(
                select(PatchedFragment)
                .options(selectinload(PatchedFragment.article))
                .join(Article, PatchedFragment.article_id == Article.id, isouter=True)
                .where(PatchedFragment.article_id.in_(article_ids))
            )
            fragments = result.scalars().all()
        else:
            # Если нет ArticleVersion, используем user_id из snapshot
            result = await self.session.execute(
                select(PatchedFragment)
                .options(selectinload(PatchedFragment.article))
                .join(Article, PatchedFragment.article_id == Article.id, isouter=True)
                .where(PatchedFragment.user_id == snapshot.user_id)
            )
            fragments = result.scalars().all()
        
        # Сортируем фрагменты по order_index из metadata_json, затем по article_number
        def get_sort_key(frag):
            metadata = frag.metadata_json or {}
            order_index = metadata.get("order_index")
            article_num = frag.article.article_number if frag.article else ""
            point_num = metadata.get("point_number") or ""
            subpoint = metadata.get("subpoint") or ""
            
            # Преобразуем article_num в число для сортировки
            try:
                article_float = float(article_num) if article_num else 999
            except:
                article_float = 999
            
            # Преобразуем point_num в число
            try:
                point_float = float(point_num) if point_num else 0
            except:
                point_float = 0
            
            # Преобразуем subpoint в число (а=1, б=2, в=3...)
            subpoint_num = 0
            if subpoint:
                subpoint_lower = subpoint.lower().strip(')')
                if subpoint_lower in 'абвгдежзийклмнопрстуфхцчшщъыьэюя':
                    subpoint_num = ord(subpoint_lower) - ord('а') + 1
            
            return (
                order_index if order_index is not None else 999999,
                article_float,
                point_float,
                subpoint_num
            )
        
        fragments = sorted(fragments, key=get_sort_key)
        
        if not fragments:
            # Создаем пустой Excel
            wb = Workbook()
            ws = wb.active
            ws.title = "Изменения"
            ws['A1'] = "Нет изменений для экспорта"
            buffer = io.BytesIO()
            wb.save(buffer)
            buffer.seek(0)
            return buffer.getvalue()
        
        # Создаем Excel книгу
        wb = Workbook()
        ws = wb.active
        ws.title = "Изменения НК РФ"
        
        # Стили
        header_font = Font(bold=True, size=12)
        header_fill = PatternFill(start_color="C6E0B4", end_color="C6E0B4", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Заголовки (как в твоей таблице)
        headers = [
            "№",
            "ИЗМЕНЯЕМАЯ/ВВОДИМАЯ НОРМА",
            "ДЕЙСТВУЮЩАЯ НОРМА НК РФ",
            "НОВАЯ НОРМА",
            "ДАТА ВСТУПЛЕНИЯ В ДЕЙСТВИЕ",
            "КОММЕНТАРИИ"
        ]
        
        # Записываем заголовки
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        
        # Данные
        row = 2
        idx = 0
        for frag in fragments:
            # Пропускаем если нет реальных изменений
            if not self._has_real_changes(frag):
                continue
            
            idx += 1
            article = frag.article
            
            # Используем article_reference из metadata_json, если есть
            metadata = frag.metadata_json or {}
            article_ref = metadata.get("article_reference")
            
            if not article_ref:
                # Fallback: формируем из данных
                article_num = article.article_number if article and article.article_number else ""
                point_num = metadata.get("point_number")
                subpoint = metadata.get("subpoint")
                
                ref_parts = []
                if point_num:
                    ref_parts.append(f"п. {point_num}")
                if subpoint:
                    ref_parts.append(f"подп. {subpoint})")
                if article_num:
                    ref_parts.append(f"ст. {article_num} НК РФ")
                
                article_ref = " ".join(ref_parts) if ref_parts else "Статья"
            
            # Получаем дату вступления в силу из metadata
            effective_date = metadata.get("effective_date") or ""
            
            # Получаем тип правки из metadata (более детальный)
            change_type_detailed = metadata.get("change_type_detailed") or str(frag.change_type)
            
            try:
                ws.cell(row=row, column=1, value=idx).border = border
                ws.cell(row=row, column=2, value=article_ref).border = border
                ws.cell(row=row, column=3, value=str(frag.before_text) if frag.before_text else "").border = border
                ws.cell(row=row, column=4, value=str(frag.after_text) if frag.after_text else "").border = border
                ws.cell(row=row, column=5, value=effective_date).border = border  # Дата из метаданных
                ws.cell(row=row, column=6, value=change_type_detailed).border = border
                
                # Настройка переноса текста для колонок с текстом
                ws.cell(row=row, column=3).alignment = Alignment(wrap_text=True, vertical='top')
                ws.cell(row=row, column=4).alignment = Alignment(wrap_text=True, vertical='top')
                
                row += 1
            except Exception as e:
                # Пропускаем проблемные фрагменты и продолжаем
                print(f"Warning: Error processing fragment {frag.id}: {e}")
                continue
        
        # Автоподбор ширины колонок
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Сохраняем в bytes
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer.getvalue()

    def _has_real_changes(self, frag: PatchedFragment) -> bool:
        """
        Проверяет, есть ли реальные изменения в фрагменте.
        Возвращает True только если есть реальное отличие между before_text и after_text.
        """
        # Нормализуем тексты для сравнения (убираем лишние пробелы)
        before = (frag.before_text or "").strip() if frag.before_text else ""
        after = (frag.after_text or "").strip() if frag.after_text else ""
        
        # Если оба пустые - нет изменений
        if not before and not after:
            return False
        
        # Если тексты одинаковые после нормализации - нет изменений
        if before == after:
            return False
        
        # Проверяем по типу изменения:
        # - added: должен быть after_text, before_text может быть пустым
        # - deleted: должен быть before_text, after_text может быть пустым
        # - modified: должны быть оба и они должны отличаться
        
        if frag.change_type == ChangeType.added:
            # Для добавления: должен быть after_text
            return bool(after)
        elif frag.change_type == ChangeType.deleted:
            # Для удаления: должен быть before_text
            return bool(before)
        elif frag.change_type == ChangeType.modified:
            # Для изменения: должны быть оба и они должны отличаться
            return bool(before and after and before != after)
        
        # Если тип не определен, проверяем простое отличие
        return before != after
    
    def _extract_point_info(self, before_text: str, after_text: str) -> str:
        """
        Извлекает информацию о пункте/подпункте из текста.
        Ищет в обоих текстах (before и after) для более точного определения места изменения.
        Возвращает строку типа "пункт 7", "пункт 7 - абзац", "подпункт 1.1" и т.д.
        """
        # Сначала пробуем извлечь из текста с изменениями (after_text)
        text_to_analyze = (after_text or "").strip() if after_text else ""
        if not text_to_analyze:
            text_to_analyze = (before_text or "").strip() if before_text else ""
        
        if not text_to_analyze:
            return ""
        
        # Ищем паттерны типа "пункт 7", "п. 7", "7.", "абзац", "подпункт 1.1" и т.д.
        patterns = [
            (r'пункт\s+(\d+)', "пункт {0}"),           # "пункт 7"
            (r'п\.\s*(\d+)', "п. {0}"),                # "п. 7"
            (r'^(\d+)\.\s', "пункт {0}"),              # "7. " в начале
            (r'подпункт\s+(\d+\.\d+)', "подпункт {0}"), # "подпункт 1.1"
            (r'^(\d+\.\d+)\.\s', "подпункт {0}"),      # "1.1. " в начале
            (r'^([а-я])\)\s', "подпункт {0}"),        # "а) " в начале
            (r'абзац', "абзац"),                       # "абзац"
        ]
        
        found_parts = []
        
        for pattern, format_str in patterns:
            matches = re.finditer(pattern, text_to_analyze, re.IGNORECASE)
            for match in matches:
                if match.groups():
                    found_parts.append(format_str.format(match.group(1)))
                else:
                    found_parts.append(format_str)
        
        # Если нашли несколько частей, объединяем их
        if found_parts:
            # Убираем дубликаты, сохраняя порядок
            seen = set()
            unique_parts = []
            for part in found_parts:
                if part.lower() not in seen:
                    seen.add(part.lower())
                    unique_parts.append(part)
            
            if len(unique_parts) > 1:
                return " - ".join(unique_parts)
            else:
                return unique_parts[0]
        
        # Если ничего не нашли, пробуем найти просто номер в начале строки
        simple_match = re.match(r'^(\d+[\.\)])', text_to_analyze)
        if simple_match:
            return f"пункт {simple_match.group(1).rstrip('.)')}"
        
        return ""

    async def export_as_text(self, snapshot_id: int) -> str:
        """Export snapshot as plain text"""
        # Используем новый метод с фильтрацией
        return await self.export_changes_only_text(snapshot_id)

    async def export_as_docx(self, snapshot_id: int) -> bytes:
        """Export snapshot as DOCX"""
        # Для DOCX тоже используем только изменения
        text_content = await self.export_changes_only_text(snapshot_id)
        
        doc = Document()
        doc.add_heading('Экспорт изменений НК РФ', 0)
        doc.add_paragraph(text_content)
        
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        return buffer.getvalue()
    
    async def export_as_excel(
        self, 
        snapshot_id: Optional[int] = None,
        workspace_file_id: Optional[int] = None,
        user_id: Optional[uuid.UUID] = None
    ) -> bytes:
        """
        FR-9: Export changes as Excel report
        Supports both snapshot_id and workspace_file_id
        
        Args:
            snapshot_id: ID снимка (snapshot) для экспорта
            workspace_file_id: ID файла рабочего пространства для экспорта
            user_id: ID пользователя (опционально)
            
        Returns:
            bytes: Excel файл в формате .xlsx
            
        Raises:
            ValueError: Если не передан ни snapshot_id, ни workspace_file_id
            ValueError: Если workspace_file не найден
            Exception: При ошибках создания Excel файла
        """
        try:
            # Валидация параметров
            if not snapshot_id and not workspace_file_id:
                raise ValueError("Either snapshot_id or workspace_file_id must be provided")
            
            # Если передан snapshot_id, используем существующий метод
            if snapshot_id:
                try:
                    return await self.export_changes_excel(snapshot_id, user_id)
                except Exception as e:
                    raise ValueError(f"Error exporting snapshot {snapshot_id}: {str(e)}")
            
            # Если передан workspace_file_id, получаем фрагменты через EditTarget
            if workspace_file_id:
                try:
                    # Проверяем, что workspace_file существует
                    result = await self.session.execute(
                        select(WorkspaceFile).where(WorkspaceFile.id == workspace_file_id)
                    )
                    workspace_file = result.scalar_one_or_none()
                    if not workspace_file:
                        raise ValueError(f"Workspace file {workspace_file_id} not found")
                    
                    # Получаем все edit_target IDs для этого workspace_file
                    result = await self.session.execute(
                        select(EditTarget.id).where(
                            EditTarget.workspace_file_id == workspace_file_id
                        )
                    )
                    target_ids = [row[0] for row in result]
                    
                    if not target_ids:
                        # Создаем пустой Excel
                        try:
                            wb = Workbook()
                            ws = wb.active
                            ws.title = "Изменения"
                            ws['A1'] = "Нет изменений для экспорта"
                            buffer = io.BytesIO()
                            wb.save(buffer)
                            buffer.seek(0)
                            return buffer.getvalue()
                        except Exception as e:
                            raise ValueError(f"Error creating empty Excel: {str(e)}")
                    
                    # Получаем фрагменты для этих targets
                    try:
                        result = await self.session.execute(
                            select(PatchedFragment)
                            .options(selectinload(PatchedFragment.article))
                            .join(Article, PatchedFragment.article_id == Article.id, isouter=True)
                            .where(PatchedFragment.edit_target_id.in_(target_ids))
                        )
                        fragments = result.scalars().all()
                        
                        # Сортируем фрагменты по order_index из metadata_json
                        def get_sort_key(frag):
                            metadata = frag.metadata_json or {}
                            order_index = metadata.get("order_index")
                            article_num = frag.article.article_number if frag.article else ""
                            point_num = metadata.get("point_number") or ""
                            subpoint = metadata.get("subpoint") or ""
                            
                            try:
                                article_float = float(article_num) if article_num else 999
                            except:
                                article_float = 999
                            
                            try:
                                point_float = float(point_num) if point_num else 0
                            except:
                                point_float = 0
                            
                            subpoint_num = 0
                            if subpoint:
                                subpoint_lower = subpoint.lower().strip(')')
                                if subpoint_lower in 'абвгдежзийклмнопрстуфхцчшщъыьэюя':
                                    subpoint_num = ord(subpoint_lower) - ord('а') + 1
                            
                            return (
                                order_index if order_index is not None else 999999,
                                article_float,
                                point_float,
                                subpoint_num
                            )
                        
                        fragments = sorted(fragments, key=get_sort_key)
                    except Exception as e:
                        raise ValueError(f"Error fetching fragments: {str(e)}")
                    
                    if not fragments:
                        # Создаем пустой Excel
                        try:
                            wb = Workbook()
                            ws = wb.active
                            ws.title = "Изменения"
                            ws['A1'] = "Нет изменений для экспорта"
                            buffer = io.BytesIO()
                            wb.save(buffer)
                            buffer.seek(0)
                            return buffer.getvalue()
                        except Exception as e:
                            raise ValueError(f"Error creating empty Excel: {str(e)}")
                    
                    # Создаем Excel книгу
                    try:
                        wb = Workbook()
                        ws = wb.active
                        ws.title = "Изменения НК РФ"
                    except Exception as e:
                        raise ValueError(f"Error creating Workbook: {str(e)}")
                    
                    # Стили
                    try:
                        header_font = Font(bold=True, size=12)
                        header_fill = PatternFill(start_color="C6E0B4", end_color="C6E0B4", fill_type="solid")
                        border = Border(
                            left=Side(style='thin'),
                            right=Side(style='thin'),
                            top=Side(style='thin'),
                            bottom=Side(style='thin')
                        )
                    except Exception as e:
                        raise ValueError(f"Error creating styles: {str(e)}")
                    
                    # Заголовки
                    headers = [
                        "№",
                        "ИЗМЕНЯЕМАЯ/ВВОДИМАЯ НОРМА",
                        "ДЕЙСТВУЮЩАЯ НОРМА НК РФ",
                        "НОВАЯ НОРМА",
                        "ДАТА ВСТУПЛЕНИЯ В ДЕЙСТВИЕ",
                        "КОММЕНТАРИИ"
                    ]
                    
                    # Записываем заголовки
                    try:
                        for col, header in enumerate(headers, 1):
                            cell = ws.cell(row=1, column=col, value=header)
                            cell.font = header_font
                            cell.fill = header_fill
                            cell.border = border
                            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                    except Exception as e:
                        raise ValueError(f"Error writing headers: {str(e)}")
                    
                    # Данные
                    row = 2
                    idx = 0
                    errors_count = 0
                    
                    for frag in fragments:
                        try:
                            # Пропускаем если нет реальных изменений
                            if not self._has_real_changes(frag):
                                continue
                            
                            idx += 1
                            
                            # Безопасное получение article
                            article = None
                            try:
                                article = frag.article
                            except Exception as e:
                                print(f"Warning: Could not load article for fragment {frag.id}: {e}")
                            
                            # Используем article_reference из metadata_json, если есть
                            metadata = frag.metadata_json or {}
                            article_ref = metadata.get("article_reference")
                            
                            if not article_ref:
                                # Fallback: формируем из данных
                                article_num = article.article_number if article and hasattr(article, 'article_number') and article.article_number else ""
                                point_num = metadata.get("point_number")
                                subpoint = metadata.get("subpoint")
                                
                                ref_parts = []
                                if point_num:
                                    ref_parts.append(f"п. {point_num}")
                                if subpoint:
                                    ref_parts.append(f"подп. {subpoint})")
                                if article_num:
                                    ref_parts.append(f"ст. {article_num} НК РФ")
                                
                                article_ref = " ".join(ref_parts) if ref_parts else "Статья"
                            
                            # Получаем дату вступления в силу из metadata
                            effective_date = metadata.get("effective_date") or ""
                            
                            # Получаем тип правки из metadata (более детальный)
                            change_type_detailed = metadata.get("change_type_detailed") or ""
                            if not change_type_detailed:
                                try:
                                    if frag.change_type:
                                        change_type_detailed = str(frag.change_type)
                                except Exception:
                                    pass
                            
                            # Записываем данные в ячейки
                            ws.cell(row=row, column=1, value=idx).border = border
                            ws.cell(row=row, column=2, value=article_ref).border = border
                            ws.cell(row=row, column=3, value=str(frag.before_text) if frag.before_text else "").border = border
                            ws.cell(row=row, column=4, value=str(frag.after_text) if frag.after_text else "").border = border
                            ws.cell(row=row, column=5, value=effective_date).border = border  # Дата из метаданных
                            ws.cell(row=row, column=6, value=change_type_detailed).border = border
                            
                            # Настройка переноса текста для колонок с текстом
                            ws.cell(row=row, column=3).alignment = Alignment(wrap_text=True, vertical='top')
                            ws.cell(row=row, column=4).alignment = Alignment(wrap_text=True, vertical='top')
                            
                            row += 1
                        except Exception as e:
                            # Пропускаем проблемные фрагменты и продолжаем
                            errors_count += 1
                            print(f"Warning: Error processing fragment {frag.id if hasattr(frag, 'id') else 'unknown'}: {e}")
                            continue
                    
                    if errors_count > 0:
                        print(f"Warning: {errors_count} fragments were skipped due to errors")
                    
                    # Автоподбор ширины колонок
                    try:
                        for column in ws.columns:
                            max_length = 0
                            column_letter = column[0].column_letter
                            for cell in column:
                                try:
                                    if cell.value and len(str(cell.value)) > max_length:
                                        max_length = len(str(cell.value))
                                except Exception:
                                    pass
                            adjusted_width = min(max_length + 2, 50)
                            ws.column_dimensions[column_letter].width = adjusted_width
                    except Exception as e:
                        print(f"Warning: Error adjusting column widths: {e}")
                    
                    # Сохраняем в bytes
                    try:
                        buffer = io.BytesIO()
                        wb.save(buffer)
                        buffer.seek(0)
                        return buffer.getvalue()
                    except Exception as e:
                        raise ValueError(f"Error saving Excel to bytes: {str(e)}")
                        
                except ValueError:
                    # Пробрасываем ValueError дальше
                    raise
                except Exception as e:
                    raise ValueError(f"Error processing workspace_file_id {workspace_file_id}: {str(e)}")
                    
        except ValueError:
            # Пробрасываем ValueError дальше
            raise
        except Exception as e:
            raise ValueError(f"Unexpected error in export_as_excel: {str(e)}")