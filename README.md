# 液态金属压力激活电路 SVG
给智能体一份芯片 datasheet，使用 Python 生成毫米单位、1:1 的正交实心矩形电路图。加工软件可对这些区域执行填充扫描。

## 用 DB100 生成压力激活走线

[下载 DB100 T形连笔便携版（Windows x64 ZIP）](https://github.com/leochiao/lm-pressure-svg-circuit/releases/download/db100-tstroke-win64/DB100-T-Stroke-Windows-x64.zip) · [发布说明与 SHA-256 校验值](https://github.com/leochiao/lm-pressure-svg-circuit/releases/tag/db100-tstroke-win64)

完整解压后，运行 `DB100/DB100.exe`。导入技能生成的 1:1 实心 SVG，按实际探头和扫描步距设置参数，预览并导出激活走线。包内附带 MAX30102 铜层 SVG，可用于试用。

## 让智能体使用
将本仓库的网址和以下指令一起发给支持读取仓库、运行 Python 的智能体：

> 读取这个仓库根目录的 SKILL.md，并获取 scripts 和 examples 两个目录。根据我给的器件型号或 datasheet 查找原厂封装图、推荐接法和去耦元件。使用 scripts/circuit_builder.py 布局并运行连通性与间距 DRC，通过后交付 1:1 实心 SVG、引脚表和检查结果。

如果平台支持安装技能，把整个仓库放入其技能目录，保留目录名 lm-pressure-svg-circuit。只能接收附件时，可上传仓库 ZIP。能否保存到后续对话取决于平台的技能安装功能。

## 看图贴片
彩色装配图按网络着色，每颗电容都有位号、容值和封装，引线指向实际焊盘对的中心。从元件面看图贴片。将黑色 1:1 加工 SVG 导入 DB100。

![MPU6050 三颗电容的贴片位置与容值](examples/mpu6050_assembly.svg)

## 运行示例
在仓库根目录使用 Python 3.7 或更高版本执行下列命令。示例和几何引擎只依赖 Python 标准库。

~~~sh
python examples/mpu6050_reference.py
~~~

脚本在当前目录生成 mpu6050_pressure_rect_1to1.svg，并打印连通性、最小间距和图形外框。几何 DRC 检查输入的矩形；每个新型号仍需对照原厂资料核对焊盘跨度、朝向及引脚网络，按实际探头和基底试样。
