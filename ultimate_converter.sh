#!/bin/bash
# 终极转换器 - PDF修复 + Word + HTML

echo "🚀 终极转换器 v2.0"
echo "功能: PDF修复 + Word转换 + 完美HTML导出"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 配置
OUTPUT_DIR="converted_files_ultimate"
WORD_TEMPLATE=""

# 检查并修复LaTeX环境
fix_latex_path() {
    if ! command -v xelatex >/dev/null 2>&1; then
        echo "🔧 修复LaTeX PATH..."
        export PATH="/Library/TeX/texbin:/usr/local/texlive/bin:$PATH"
        
        if command -v xelatex >/dev/null 2>&1; then
            echo "✅ LaTeX PATH修复成功"
        else
            echo "❌ LaTeX未安装，请运行: brew install --cask basictex"
            return 1
        fi
    fi
    return 0
}

# 创建可工作的PDF转换函数
convert_pdf_robust() {
    local file="$1"
    local basename="$2"
    local output_path="$3"
    
    echo "    🔧 尝试强健PDF转换..."
    
    # 方法1: 使用最小模板
    pandoc "$file" -o "$output_path" \
        --pdf-engine=xelatex \
        --template=minimal_template.tex \
        --toc \
        2>/dev/null && return 0
    
    # 方法2: 无模板，基础设置
    pandoc "$file" -o "$output_path" \
        --pdf-engine=xelatex \
        -V CJKmainfont="Arial Unicode MS" \
        -V geometry:margin=2cm \
        --toc \
        2>/dev/null && return 0
    
    # 方法3: 使用默认引擎
    pandoc "$file" -o "$output_path" \
        --pdf-engine=xelatex \
        --toc \
        2>/dev/null && return 0
    
    # 方法4: 转HTML再转PDF（使用weasyprint）
    if command -v weasyprint >/dev/null 2>&1; then
        echo "    🔄 尝试HTML→PDF路径..."
        pandoc "$file" -o "${basename}_temp.html" --standalone --self-contained
        weasyprint "${basename}_temp.html" "$output_path" 2>/dev/null
        rm -f "${basename}_temp.html"
        [ -f "$output_path" ] && return 0
    fi
    
    return 1
}

# 创建HTML转换函数
convert_html_complete() {
    local file="$1"
    local basename="$2"
    local output_path="$3"
    
    echo "    🌐 转换HTML（完美显示）..."
    
    # 使用自定义HTML模板
    if [ -f "html_template.html" ]; then
        pandoc "$file" -o "$output_path" \
            --template=html_template.html \
            --standalone \
            --self-contained \
            --toc \
            --toc-depth=3 \
            2>/dev/null && return 0
    fi
    
    # 回退到标准HTML
    pandoc "$file" -o "$output_path" \
        --standalone \
        --self-contained \
        --toc \
        --toc-depth=3 \
        --css=<(cat << 'CSSEOF'
body {
    font-family: "SimSun", serif;
    font-size: 14pt;
    line-height: 1.57;
    margin: 2.5cm 2cm;
    text-align: justify;
}
h1, h2, h3 { font-family: "SimSun", serif; font-weight: bold; }
h1 { font-size: 16pt; text-align: center; }
h2 { font-size: 16pt; }
p { text-indent: 2em; margin-bottom: 1.2em; }
table { border-collapse: collapse; width: 100%; border: 1px solid #000; }
th, td { border: 1px solid #000; padding: 8px; }
th { background: #f5f5f5; font-weight: bold; text-align: center; }
CSSEOF
) \
        2>/dev/null && return 0
    
    return 1
}

# 主转换函数
convert_ultimate_file() {
    local file="$1"
    local basename=$(basename "$file" .md)
    local processed_file="${basename}_processed.md"
    
    echo "📝 处理文件: $file"
    
    # Mermaid预处理（如果可用）
    if command -v mmdc >/dev/null 2>&1 && [ -f "enhanced_mermaid_processor.py" ]; then
        echo "  🎨 预处理Mermaid图表..."
        python3 enhanced_mermaid_processor.py "$file" "$processed_file" "mermaid_images"
        conversion_file="$processed_file"
    else
        echo "  ⚠️ 跳过Mermaid处理"
        conversion_file="$file"
    fi
    
    # PDF转换 - 多种方法尝试
    echo "  📄 转换PDF..."
    if convert_pdf_robust "$conversion_file" "$basename" "$OUTPUT_DIR/pdf/${basename}.pdf"; then
        echo "    ✅ PDF转换成功"
    else
        echo "    ❌ PDF转换失败"
    fi
    
    # Word转换
    echo "  📄 转换Word..."
    if [ ! -z "$WORD_TEMPLATE" ]; then
        pandoc "$conversion_file" -o "$OUTPUT_DIR/word/${basename}.docx" \
            $WORD_TEMPLATE --toc --toc-depth=3 2>/dev/null
    else
        pandoc "$conversion_file" -o "$OUTPUT_DIR/word/${basename}.docx" \
            --toc --toc-depth=3 2>/dev/null
    fi
    
    if [ $? -eq 0 ]; then
        echo "    ✅ Word转换成功"
    else
        echo "    ❌ Word转换失败"
    fi
    
    # HTML转换
    echo "  🌐 转换HTML..."
    if convert_html_complete "$conversion_file" "$basename" "$OUTPUT_DIR/html/${basename}.html"; then
        echo "    ✅ HTML转换成功"
    else
        echo "    ❌ HTML转换失败"
    fi
    
    # 清理临时文件
    [ -f "$processed_file" ] && rm "$processed_file"
    
    echo "  ──────────────────"
}

# 主程序开始
echo "🔧 初始化环境..."

# 修复LaTeX环境
fix_latex_path

# 检查Word模板
if [ -f "reference.docx" ]; then
    WORD_TEMPLATE="--reference-doc=reference.docx"
    echo "📋 使用Word模板: reference.docx"
fi

# 创建输出目录
mkdir -p "$OUTPUT_DIR"/{pdf,word,html}
mkdir -p mermaid_images

# 创建必要的模板（如果不存在）
[ ! -f "minimal_template.tex" ] && python3 create_working_template.py
[ ! -f "html_template.html" ] && python3 html_exporter.py

# 检查markdown文件
if ! ls *.md 1> /dev/null 2>&1; then
    echo "❌ 当前目录没有找到.md文件"
    exit 1
fi

# 统计文件
total_files=$(ls -1 *.md | wc -l | tr -d ' ')
echo "📊 找到 $total_files 个markdown文件"
echo ""

# 处理每个文件
for file in *.md; do
    convert_ultimate_file "$file"
done

# 统计结果
pdf_count=$(find "$OUTPUT_DIR/pdf" -name "*.pdf" 2>/dev/null | wc -l | tr -d ' ')
word_count=$(find "$OUTPUT_DIR/word" -name "*.docx" 2>/dev/null | wc -l | tr -d ' ')
html_count=$(find "$OUTPUT_DIR/html" -name "*.html" 2>/dev/null | wc -l | tr -d ' ')

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📈 终极转换统计:"
echo "   总文件数: $total_files"
echo "   PDF成功: $pdf_count"
echo "   Word成功: $word_count"
echo "   HTML成功: $html_count"
echo "   输出目录: $OUTPUT_DIR/"

# 清理临时文件
rm -f mermaid_config.json minimal_template.tex html_template.html 2>/dev/null

if [ "$pdf_count" -gt 0 ] || [ "$word_count" -gt 0 ] || [ "$html_count" -gt 0 ]; then
    echo "🎉 终极转换完成！正在打开输出文件夹..."
    open "$OUTPUT_DIR"
else
    echo "❌ 所有格式转换失败，请检查环境配置"
fi
