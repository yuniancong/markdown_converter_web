#!/usr/bin/env python3
# 增强版Mermaid处理器 - 高清输出

import sys
import re
import os
import subprocess
import hashlib
import shutil
from pathlib import Path
from typing import Optional, Tuple


def process_mermaid_blocks(
    input_file: str,
    output_file: str,
    img_dir: str,
    *,
    config_path: Optional[str] = None,
    mmdc_path: Optional[str] = None,
) -> Tuple[int, bool]:
    """渲染markdown中的mermaid代码块并替换为高分辨率PNG引用"""

    input_path = Path(input_file).resolve()
    output_path = Path(output_file).resolve()
    base_dir = output_path.parent

    images_dir = Path(img_dir)
    if not images_dir.is_absolute():
        images_dir = base_dir / images_dir
    images_dir.mkdir(parents=True, exist_ok=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()

    mermaid_pattern = r'```mermaid\n(.*?)\n```'
    mermaid_blocks = re.findall(mermaid_pattern, content, re.DOTALL)

    if not mermaid_blocks:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return 0, True

    cli = mmdc_path or shutil.which('mmdc')
    if cli is None:
        print("⚠️ Mermaid CLI (mmdc) 未安装，跳过图表渲染")
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return 0, False

    processed_content = content

    config_path_obj = Path(config_path) if config_path else images_dir / "mermaid_config.json"
    mermaid_config = '''{
        "theme": "default",
        "themeVariables": {
            "fontSize": "18px",
            "fontFamily": "SimSun, serif"
        },
        "flowchart": {
            "curve": "basis",
            "nodeSpacing": 50,
            "rankSpacing": 80
        },
        "gantt": {
            "fontSize": 16,
            "gridLineStartPadding": 350,
            "bottomPadding": 50
        }
    }'''

    with open(config_path_obj, 'w', encoding='utf-8') as f:
        f.write(mermaid_config)

    for mermaid_code in mermaid_blocks:
        code_hash = hashlib.md5(mermaid_code.encode()).hexdigest()[:8]
        mermaid_file = images_dir / f"mermaid_{code_hash}.mmd"
        png_file = images_dir / f"mermaid_{code_hash}.png"

        with open(mermaid_file, 'w', encoding='utf-8') as f:
            f.write(mermaid_code)

        try:
            cmd = [
                cli,
                '-i', str(mermaid_file),
                '-o', str(png_file),
                '-s', '4',
                '-b', 'white',
                '--width', '2400',
                '--height', '1800',
                '-c', str(config_path_obj)
            ]

            subprocess.run(cmd, check=True, capture_output=True, text=True)

            old_block = f'```mermaid\n{mermaid_code}\n```'
            relative_png = Path("mermaid_images") / png_file.name
            new_block = f'![Mermaid图表]({relative_png.as_posix()}){{width=100%}}'
            processed_content = processed_content.replace(old_block, new_block, 1)

            print(f"✅ 高清转换Mermaid图表: {png_file}")

        except subprocess.CalledProcessError as e:
            print(f"❌ Mermaid转换失败: {e}")
            if e.stderr:
                print(f"错误输出: {e.stderr}")
            old_block = f'```mermaid\n{mermaid_code}\n```'
            new_block = f'**[Mermaid图表 - 转换失败]**\n\n```\n{mermaid_code}\n```'
            processed_content = processed_content.replace(old_block, new_block, 1)
        finally:
            if mermaid_file.exists():
                mermaid_file.unlink()

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(processed_content)

    return len(mermaid_blocks), True


if __name__ == "__main__":
    if len(sys.argv) < 4 or len(sys.argv) > 6:
        print("用法: python3 enhanced_mermaid_processor.py input.md output.md img_dir [config_path] [mmdc_path]")
        sys.exit(1)

    input_file, output_file, img_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    config_arg = sys.argv[4] if len(sys.argv) >= 5 else None
    mmdc_arg = sys.argv[5] if len(sys.argv) >= 6 else None

    count, available = process_mermaid_blocks(
        input_file,
        output_file,
        img_dir,
        config_path=config_arg,
        mmdc_path=mmdc_arg,
    )
    if available:
        print(f"处理了 {count} 个Mermaid图表")
    else:
        print("Mermaid CLI 未就绪，未处理任何图表")
