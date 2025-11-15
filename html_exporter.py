#!/usr/bin/env python3
# HTML导出器 - 完美显示所有内容

import os
import re
import subprocess
import base64
from pathlib import Path
from urllib.parse import urlparse, unquote

def create_html_template():
    """创建HTML模板，基于CSS样式"""
    
    # 读取CSS文件（如果存在）
    css_content = ""
    if os.path.exists("fangangeshi1111.css"):
        with open("fangangeshi1111.css", 'r', encoding='utf-8') as f:
            original_css = f.read()
        
        # 转换CSS为HTML适用格式
        css_content = convert_css_for_html(original_css)
    else:
        css_content = get_default_html_css()
    
    html_template = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>$title$</title>
    <style>
{css_content}
    </style>
</head>
<body>
    <div class="document">
        $if(title)$
        <div class="title-page">
            <h1 class="document-title">$title$</h1>
        </div>
        <div class="page-break"></div>
        $endif$
        
        $if(toc)$
        <div class="toc-page">
            <h2>目录</h2>
            $toc$
        </div>
        <div class="page-break"></div>
        $endif$
        
        <div class="content">
            $body$
        </div>
    </div>
    
    <!-- 页码 -->
    <div class="page-number"></div>
    
    <script>
    // 添加页码
    function addPageNumbers() {{
        const pages = document.querySelectorAll('.page-break');
        pages.forEach((page, index) => {{
            const pageNum = document.createElement('div');
            pageNum.className = 'page-footer';
            pageNum.textContent = index + 1;
            page.appendChild(pageNum);
        }});
    }}
    
    // 处理Mermaid图表
    function processMermaid() {{
        const mermaidBlocks = document.querySelectorAll('pre code.language-mermaid');
        mermaidBlocks.forEach(block => {{
            const mermaidCode = block.textContent;
            const wrapper = document.createElement('div');
            wrapper.className = 'mermaid-wrapper';
            wrapper.innerHTML = '<div class="mermaid">' + mermaidCode + '</div>';
            block.parentNode.replaceWith(wrapper);
        }});
    }}
    
    document.addEventListener('DOMContentLoaded', function() {{
        addPageNumbers();
        processMermaid();
        
        // 加载Mermaid库
        const script = document.createElement('script');
        script.src = 'https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js';
        script.onload = function() {{
            mermaid.initialize({{ 
                theme: 'default',
                fontFamily: 'SimSun, serif',
                fontSize: '16px'
            }});
            mermaid.init();
        }};
        document.head.appendChild(script);
    }});
    </script>
</body>
</html>"""
    
    return html_template

def convert_css_for_html(css_content):
    """将Typora CSS转换为HTML适用的CSS"""
    
    # 提取关键变量
    font_family = re.search(r'--font-family-main:\s*"([^"]*)"', css_content)
    title_size = re.search(r'--font-size-title:\s*(\d+)pt', css_content)
    body_size = re.search(r'--font-size-body:\s*(\d+)pt', css_content)
    line_height = re.search(r'--line-height:\s*(\d+)pt', css_content)
    
    font_family = font_family.group(1) if font_family else "SimSun, serif"
    title_size = title_size.group(1) + "pt" if title_size else "16pt"
    body_size = body_size.group(1) + "pt" if body_size else "14pt"
    line_height = line_height.group(1) + "pt" if line_height else "22pt"
    
    html_css = f"""
/* 基于Typora CSS的HTML样式 */
body {{
    font-family: {font_family};
    font-size: {body_size};
    line-height: {line_height};
    color: #000000;
    background-color: #ffffff;
    margin: 0;
    padding: 2.5cm 2cm 2cm 2cm;
    text-align: justify;
}}

.document {{
    max-width: none;
    margin: 0 auto;
}}

/* 标题样式 */
h1, h2, h3, h4, h5, h6 {{
    font-family: {font_family};
    font-weight: bold;
    color: #000000;
    margin-top: {line_height};
    margin-bottom: calc({line_height} / 2);
}}

h1 {{
    font-size: {title_size};
    text-align: center;
    page-break-before: always;
}}

h2 {{
    font-size: {title_size};
    text-align: left;
}}

h3, h4, h5, h6 {{
    font-size: {body_size};
}}

/* 段落样式 */
p {{
    font-size: {body_size};
    line-height: {line_height};
    margin: 0 0 {line_height} 0;
    text-align: justify;
    text-indent: 2em;
}}

/* 列表样式 */
ul, ol {{
    font-size: {body_size};
    line-height: {line_height};
    margin-bottom: {line_height};
    padding-left: 2em;
}}

/* 表格样式 */
table {{
    font-size: {body_size};
    line-height: {line_height};
    border-collapse: collapse;
    width: 100%;
    margin: {line_height} 0;
    border: 1px solid #000;
}}

th, td {{
    border: 1px solid #000;
    padding: 8px 12px;
    text-align: left;
    vertical-align: top;
}}

th {{
    background-color: #f5f5f5;
    font-weight: bold;
    text-align: center;
}}

/* 图片样式 */
img {{
    max-width: 100%;
    height: auto;
    margin: {line_height} 0;
    display: block;
    margin-left: auto;
    margin-right: auto;
}}

/* Mermaid图表样式 */
.mermaid-wrapper {{
    text-align: center;
    margin: {line_height} 0;
}}

.mermaid {{
    display: inline-block;
    background: white;
    border: 1px solid #ddd;
    border-radius: 4px;
    padding: 1em;
}}

/* 代码样式 */
pre {{
    background-color: #f5f5f5;
    padding: 1em;
    border-radius: 5px;
    margin: {line_height} 0;
    overflow-x: auto;
    font-family: "Courier New", monospace;
}}

code {{
    font-family: "Courier New", monospace;
    background-color: #f5f5f5;
    padding: 2px 4px;
    border-radius: 3px;
}}

/* 目录样式 */
.toc-page {{
    page-break-after: always;
}}

.toc-page h2 {{
    text-align: center;
    font-weight: bold;
    margin-bottom: {line_height};
}}

/* 页面分割 */
.page-break {{
    page-break-before: always;
}}

/* 打印样式 */
@media print {{
    @page {{
        size: A4;
        margin-top: 2.5cm;
        margin-bottom: 2cm;
        margin-left: 2cm;
        margin-right: 2cm;
        
        @bottom-center {{
            content: counter(page);
            font-family: {font_family};
            font-size: 9pt;
        }}
    }}
    
    body {{
        margin: 0;
        padding: 0;
    }}
    
    .page-break {{
        page-break-before: always;
    }}
}}

/* 标题页样式 */
.title-page {{
    text-align: center;
    page-break-after: always;
    height: 100vh;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
}}

.document-title {{
    font-size: calc({title_size} * 1.5);
    margin-bottom: calc({line_height} * 3);
}}
"""
    
    return html_css

def get_default_html_css():
    """默认HTML CSS样式"""
    return """
/* 默认样式 */
body {
    font-family: "SimSun", serif;
    font-size: 14pt;
    line-height: 22pt;
    color: #000000;
    background-color: #ffffff;
    margin: 0;
    padding: 2.5cm 2cm 2cm 2cm;
    text-align: justify;
}

h1, h2, h3, h4, h5, h6 {
    font-family: "SimSun", serif;
    font-weight: bold;
    color: #000000;
}

h1 {
    font-size: 16pt;
    text-align: center;
}

h2 {
    font-size: 16pt;
}

h3, h4, h5, h6 {
    font-size: 14pt;
}

p {
    text-indent: 2em;
    margin-bottom: 22pt;
}

table {
    border-collapse: collapse;
    width: 100%;
    margin: 22pt 0;
    border: 1px solid #000;
}

th, td {
    border: 1px solid #000;
    padding: 8px 12px;
}

th {
    background-color: #f5f5f5;
    font-weight: bold;
    text-align: center;
}

img {
    max-width: 100%;
    height: auto;
    display: block;
    margin: 22pt auto;
}
"""

def embed_images_in_html(html_content, base_dir):
    """将图片嵌入HTML作为base64"""
    
    def resolve_image_path(img_path: str) -> Path:
        parsed = urlparse(img_path)
        if parsed.scheme == 'file':
            return Path(unquote(parsed.path))

        candidate = Path(img_path)
        if candidate.is_absolute():
            return candidate

        return Path(base_dir) / candidate

    def replace_image(match):
        img_path = match.group(1)
        full_path = resolve_image_path(img_path)
        
        if full_path.exists():
            try:
                with open(full_path, 'rb') as f:
                    img_data = f.read()
                
                # 检测图片格式
                suffix = full_path.suffix.lower()
                if suffix in ('.png', '.jpg', '.jpeg', '.gif', '.svg'):
                    if suffix == '.svg':
                        mime_type = 'image/svg+xml'
                    elif suffix == '.png':
                        mime_type = 'image/png'
                    elif suffix in ('.jpg', '.jpeg'):
                        mime_type = 'image/jpeg'
                    elif suffix == '.gif':
                        mime_type = 'image/gif'
                    
                    if suffix != '.svg':
                        base64_data = base64.b64encode(img_data).decode('utf-8')
                        return f'src="data:{mime_type};base64,{base64_data}"'
                    else:
                        svg_content = img_data.decode('utf-8')
                        return f'src="data:{mime_type};charset=utf-8,{svg_content}"'
                
            except Exception as e:
                print(f"⚠️ 无法嵌入图片 {img_path}: {e}")
        
        return f'src="{img_path}"'  # 回退到原始路径
    
    # 替换所有图片引用
    html_content = re.sub(r'src="([^"]+)"', replace_image, html_content)
    
    return html_content

def main():
    print("🌐 创建HTML导出器...")
    
    # 创建HTML模板
    template = create_html_template()
    
    with open("html_template.html", 'w', encoding='utf-8') as f:
        f.write(template)
    
    print("✅ HTML模板已创建: html_template.html")

if __name__ == "__main__":
    main()
