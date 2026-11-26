"""示例场景：同一个参数同时确定黄点的横坐标和损失。"""

from pathlib import Path

from manim import (
    DOWN, LEFT, UP, Axes, Create, Dot, FadeIn, LaggedStart, Line, Polygon,
    Text, ValueTracker, VGroup, always_redraw, linear,
)

from anytomanim.voiceover import MiMoService, NarratedScene


class GradientStep(NarratedScene):
    def construct(self):
        beats = Path(__file__).resolve().parents[1] / "beats.json"
        self.set_speech_service(MiMoService(beats_file=beats))
        self.camera.background_color = "#101725"
        axes = Axes(
            x_range=[-2.25, 2.25, 1], y_range=[0, 5, 1],
            x_length=12, y_length=5, tips=False,
            axis_config={"color": "#8294AD", "stroke_width": 2},
        ).shift(0.25 * UP)
        curve = axes.plot(lambda x: x * x, x_range=[-2.2, 2.2], color="#67DECE")
        formula = Text("f(x) = x²", font_size=38, color="#BCEDE7").next_to(axes, UP)
        x = ValueTracker(2.0)
        point = Dot(color="#FFD166", radius=0.115).set_z_index(2)
        ticks = VGroup(*[
            Text(str(tick), font_size=27).next_to(axes.c2p(tick, 0), DOWN, buff=0.12)
            for tick in (0, 1, 2)
        ])
        for tick in (1, 4):
            ticks.add(Text(str(tick), font_size=27).next_to(axes.c2p(0, tick), LEFT))

        def loss_level():
            height = x.get_value() ** 2
            left, right = axes.c2p(-2.2, height), axes.c2p(2.2, height)
            area = Polygon(axes.c2p(-2.2, 0), axes.c2p(2.2, 0), right, left,
                           stroke_width=0, fill_color="#2BA9AD", fill_opacity=0.27)
            return VGroup(area, Line(left, right, color="#50969B", stroke_width=2))

        def position(marker):
            value = x.get_value()
            marker.move_to(axes.c2p(value, value * value))

        position(point)
        point.add_updater(position)
        with self.voiceover(beat="b01") as tracker:
            self.play(
                LaggedStart(Create(axes), FadeIn(ticks), Create(curve), FadeIn(formula), FadeIn(point),
                            lag_ratio=0.4),
                run_time=tracker.duration * 0.9,
            )
        level = always_redraw(loss_level).set_z_index(-1)
        self.add(level)
        for beat, destination in [("b02", 1.0), ("b03", 0.5)]:
            with self.voiceover(beat=beat) as tracker:
                mark = Dot(point.get_center(), radius=0.075, color="#91A8BA")
                self.add(mark)
                self.play(x.animate.set_value(destination),
                          run_time=tracker.duration * 0.9, rate_func=linear)
