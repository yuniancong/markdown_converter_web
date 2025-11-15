#!/bin/bash
echo "🔍 详细PDF转换问题诊断..."

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📋 检查LaTeX环境:"

# 检查XeLaTeX
if command -v xelatex >/dev/null 2>&1; then
    echo "✅ XeLaTeX已安装: $(xelatex --version | head -1)"
else
    echo "❌ XeLaTeX未安装"
    echo "修复方案: brew reinstall basictex"
fi

# 检查PATH
echo "📂 当前PATH包含LaTeX: $(echo $PATH | grep -o '/Library/TeX/texbin' || echo '❌ LaTeX不在PATH中')"

# 检查字体
echo ""
echo "📋 检查系统字体:"
echo "可用中文字体列表:"
fc-list :lang=zh | head -10

# 测试简单LaTeX编译
echo ""
echo "📋 测试LaTeX编译:"
cat > test_latex.tex << 'TEXEOF'
\documentclass{article}
\usepackage{xeCJK}
\setCJKmainfont{Arial Unicode MS}
\begin{document}
测试中文
\end{document}
TEXEOF

if xelatex test_latex.tex >/dev/null 2>&1; then
    echo "✅ LaTeX编译成功"
    rm -f test_latex.*
else
    echo "❌ LaTeX编译失败"
    echo "错误信息:"
    xelatex test_latex.tex 2>&1 | tail -5
    rm -f test_latex.*
fi

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
