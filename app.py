# -*- coding: utf-8 -*-
"""
鱿鱼价值解算器 —— PyQt6 桌面界面

拖动「总人数 / 鱿鱼赔率 / 有效筹码 / 当前还站着」四个输入，
实时给出当前状态的全部价值指标，并展示各阶段完整价值表。

启动： H:\\Python311\\python.exe H:\\Projects\\squid-solver\\app.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QSpinBox, QDoubleSpinBox, QSlider,
    QGridLayout, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

from core.squid_value import (
    SquidConfig, ev_stand, squid_prob, bounty, per_hand_ante, expected_hands,
)
from core.squid_pot import equivalent_pot, equivalent_spr, required_equity_allin, BLINDS


def spr_label(spr: float) -> str:
    if spr >= 10:
        return "≈ 普通单加注底池(松)"
    if spr >= 5.5:
        return "≈ 单加注底池"
    if spr >= 2.5:
        return "≈ 3bet 底池"
    if spr >= 1.2:
        return "≈ 4bet 底池(临界承诺)"
    return "≈ 全下/已承诺"


class SquidSolver(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("鱿鱼价值解算器")
        self.resize(880, 640)
        self._build_ui()
        self.recalc()

    # ---------- UI 构建 ----------
    def _build_ui(self):
        root = QVBoxLayout(self)

        # 顶部输入区
        inputs = QGroupBox("输入")
        form = QGridLayout(inputs)

        self.players_spin = QSpinBox()
        self.players_spin.setRange(2, 12)
        self.players_spin.setValue(6)

        self.reward_spin = QDoubleSpinBox()
        self.reward_spin.setRange(0.5, 1000)
        self.reward_spin.setDecimals(1)
        self.reward_spin.setSingleStep(1.0)
        self.reward_spin.setValue(10.0)
        self.reward_spin.setSuffix(" BB")

        self.stack_spin = QSpinBox()
        self.stack_spin.setRange(1, 1000)
        self.stack_spin.setValue(100)
        self.stack_spin.setSuffix(" BB")

        self.k_slider = QSlider(Qt.Orientation.Horizontal)
        self.k_slider.setRange(2, 6)
        self.k_slider.setValue(6)
        self.k_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.k_slider.setTickInterval(1)
        self.k_label = QLabel("6")
        self.k_label.setMinimumWidth(28)

        form.addWidget(QLabel("总人数 P"), 0, 0)
        form.addWidget(self.players_spin, 0, 1)
        form.addWidget(QLabel("鱿鱼赔率 R（输家付每人）"), 0, 2)
        form.addWidget(self.reward_spin, 0, 3)
        form.addWidget(QLabel("有效筹码"), 1, 0)
        form.addWidget(self.stack_spin, 1, 1)
        form.addWidget(QLabel("当前还站着 k"), 1, 2)
        kbox = QHBoxLayout()
        kbox.addWidget(self.k_slider)
        kbox.addWidget(self.k_label)
        form.addLayout(kbox, 1, 3)
        root.addWidget(inputs)

        # 当前状态大字区
        self.status = QGroupBox("当前状态")
        sgrid = QGridLayout(self.status)
        self._metric_widgets = {}
        metrics = [
            ("ev", "站着 EV"), ("squid", "当鱿鱼概率"),
            ("ante", "每手滴血(等效Ante)"), ("bounty", "赢这手价值"),
            ("pot", "等效底池"), ("spr", "等效 SPR"),
            ("req", "全下所需胜率"), ("feel", "打法手感"),
        ]
        for i, (key, name) in enumerate(metrics):
            r, c = divmod(i, 4)
            cell = QVBoxLayout()
            cap = QLabel(name)
            cap.setStyleSheet("color:#888;font-size:11px;")
            val = QLabel("—")
            f = QFont(); f.setPointSize(16); f.setBold(True)
            val.setFont(f)
            cell.addWidget(cap)
            cell.addWidget(val)
            box = QFrame(); box.setLayout(cell)
            box.setFrameShape(QFrame.Shape.StyledPanel)
            sgrid.addWidget(box, r, c)
            self._metric_widgets[key] = val
        root.addWidget(self.status)

        # 完整价值表
        tbl_box = QGroupBox("各阶段完整价值表")
        tv = QVBoxLayout(tbl_box)
        self.table = QTableWidget()
        cols = ["还站着 k", "站着EV", "鱿鱼概率", "滴血/Ante",
                "赢这手价值", "等效底池", f"SPR", "全下所需胜率"]
        self.table.setColumnCount(len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tv.addWidget(self.table)
        self.note = QLabel()
        self.note.setStyleSheet("color:#888;")
        tv.addWidget(self.note)
        root.addWidget(tbl_box, 1)

        # 信号
        self.players_spin.valueChanged.connect(self._on_players_changed)
        self.reward_spin.valueChanged.connect(self.recalc)
        self.stack_spin.valueChanged.connect(self.recalc)
        self.k_slider.valueChanged.connect(self.recalc)

    def _on_players_changed(self):
        p = self.players_spin.value()
        self.k_slider.setRange(2, p)
        if self.k_slider.value() > p:
            self.k_slider.setValue(p)
        self.recalc()

    # ---------- 计算与刷新 ----------
    def cfg(self) -> SquidConfig:
        return SquidConfig(self.players_spin.value(), self.reward_spin.value())

    def recalc(self):
        cfg = self.cfg()
        stack = self.stack_spin.value()
        k = self.k_slider.value()
        self.k_label.setText(str(k))

        # 当前状态
        ev = ev_stand(k, cfg)
        sp = squid_prob(k, cfg) * 100
        ante = per_hand_ante(k, cfg)
        bty = bounty(k, cfg)
        pot = equivalent_pot(k, cfg)
        spr = equivalent_spr(k, stack, cfg)
        req = required_equity_allin(k, stack, cfg) * 100

        m = self._metric_widgets
        m["ev"].setText(f"{ev:+.1f} BB")
        m["ev"].setStyleSheet("color:%s" % ("#2e7d32" if ev >= 0 else "#c62828"))
        m["squid"].setText(f"{sp:.1f}%")
        m["ante"].setText(f"{ante:.1f} BB")
        m["bounty"].setText(f"{bty:.1f} BB")
        m["pot"].setText(f"{pot:.1f} BB")
        m["spr"].setText(f"{spr:.1f}")
        m["req"].setText(f"{req:.0f}%")
        m["feel"].setText(spr_label(spr))

        # 完整表
        rows = list(range(cfg.players, 1, -1))
        self.table.setRowCount(len(rows))
        for i, n in enumerate(rows):
            vals = [
                str(n),
                f"{ev_stand(n, cfg):+.1f}",
                f"{squid_prob(n, cfg)*100:.1f}%",
                f"{per_hand_ante(n, cfg):.1f}",
                f"{bounty(n, cfg):.1f}",
                f"{equivalent_pot(n, cfg):.1f}",
                f"{equivalent_spr(n, stack, cfg):.1f}",
                f"{required_equity_allin(n, stack, cfg)*100:.0f}%",
            ]
            for c, text in enumerate(vals):
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if n == k:
                    item.setBackground(QColor("#fff3cd"))
                self.table.setItem(i, c, item)

        self.note.setText(
            f"P={cfg.players}人, R={cfg.reward:g}BB → 鱿鱼总损失 {cfg.squid_penalty:g}BB；"
            f"对称下期望约 {expected_hands(cfg):.1f} 手决出鱿鱼。"
            f" 正常死钱按 {BLINDS}BB 计。黄色行=当前 k。"
        )


def main():
    app = QApplication(sys.argv)
    w = SquidSolver()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
