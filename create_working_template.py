#!/usr/bin/env python3
# 创建可工作的LaTeX模板

def create_minimal_template():
    """创建最小可工作的LaTeX模板"""
    template = r'''\documentclass[14pt,a4paper]{article}

% 基础包
\usepackage[utf8]{inputenc}
\usepackage{xeCJK}

% 尝试多种字体回退
\IfFontExistsTF{SimSun}{
    \setCJKmainfont{SimSun}
}{
    \IfFontExistsTF{Arial Unicode MS}{
        \setCJKmainfont{Arial Unicode MS}
    }{
        \IfFontExistsTF{STSong}{
            \setCJKmainfont{STSong}
        }{
            \setCJKmainfont{PingFang SC}
        }
    }
}

% 页面设置
\usepackage[top=2.5cm,bottom=2cm,left=2cm,right=2cm]{geometry}

% 标题格式 - 不自动编号
\usepackage{titlesec}
\titleformat{\section}{\Large\bfseries\centering}{}{}{}
\titleformat{\subsection}{\large\bfseries}{}{}{}
\titleformat{\subsubsection}{\normalsize\bfseries}{}{}{}

% 段落设置
\usepackage{indentfirst}
\setlength{\parindent}{2em}
\setlength{\parskip}{0pt}

% 行距
\renewcommand{\baselinestretch}{1.57}

% 图片支持
\usepackage{graphicx}
\usepackage{float}
\graphicspath{{./}{./mermaid_images/}}

% 表格支持
\usepackage{longtable}
\usepackage{booktabs}
\usepackage{array}

% 列表支持
\usepackage{enumitem}

% 页码设置
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\fancyfoot[C]{\small\thepage}
\renewcommand{\headrulewidth}{0pt}

% 超链接
\usepackage{hyperref}
\hypersetup{colorlinks=true,linkcolor=black,urlcolor=black}

\begin{document}

$if(title)$
\title{\Large\bfseries $title$}
\author{}
\date{}
\maketitle
\newpage
$endif$

$if(toc)$
\tableofcontents
\newpage
$endif$

$body$

\end{document}'''
    
    return template

def main():
    template = create_minimal_template()
    
    with open("minimal_template.tex", 'w', encoding='utf-8') as f:
        f.write(template)
    
    print("✅ 创建最小工作模板: minimal_template.tex")

if __name__ == "__main__":
    main()
