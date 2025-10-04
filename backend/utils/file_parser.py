"""
文件解析工具 - 支持txt, docx, pdf等格式
"""
import os
from typing import Optional
import chardet
from docx import Document
from PyPDF2 import PdfReader


class FileParser:
    """文件解析器"""
    
    @staticmethod
    def parse_file(file_path: str) -> Optional[str]:
        """
        解析文件内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            文本内容，解析失败返回None
        """
        file_ext = os.path.splitext(file_path)[1].lower()
        
        try:
            if file_ext == '.txt':
                return FileParser._parse_txt(file_path)
            elif file_ext == '.docx':
                return FileParser._parse_docx(file_path)
            elif file_ext == '.pdf':
                return FileParser._parse_pdf(file_path)
            else:
                return None
        except Exception as e:
            print(f"文件解析失败: {str(e)}")
            return None
    
    @staticmethod
    def _parse_txt(file_path: str) -> str:
        """解析txt文件"""
        # 自动检测编码
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            detected = chardet.detect(raw_data)
            encoding = detected['encoding'] or 'utf-8'
        
        # 读取内容
        with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
            return f.read()
    
    @staticmethod
    def _parse_docx(file_path: str) -> str:
        """解析docx文件"""
        doc = Document(file_path)
        paragraphs = [paragraph.text for paragraph in doc.paragraphs]
        return '\n'.join(paragraphs)
    
    @staticmethod
    def _parse_pdf(file_path: str) -> str:
        """解析pdf文件"""
        reader = PdfReader(file_path)
        text_parts = []
        
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)
        
        return '\n'.join(text_parts)
    
    @staticmethod
    def is_supported_format(filename: str) -> bool:
        """检查文件格式是否支持"""
        supported_formats = ['.txt', '.docx', '.pdf']
        file_ext = os.path.splitext(filename)[1].lower()
        return file_ext in supported_formats

