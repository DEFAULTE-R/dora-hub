import pytest


def test_import_main():
    from dora_mujoco_husky.main import main

    # Check that everything is working, and catch dora Runtime Exception as we're not running in a dora dataflow.
    with pytest.raises(RuntimeError):
        main()


@pytest.mark.parametrize("headless", [True, False])
def test_simulation_steps_and_publishes(monkeypatch, headless):
    from contextlib import nullcontext
    from types import SimpleNamespace
    from unittest.mock import MagicMock, Mock

    import mujoco
    import pyarrow as pa

    import dora_mujoco_husky.main as simulation

    # Exercise real MuJoCo stepping without downloading the Husky mesh assets.
    model = mujoco.MjModel.from_xml_string("""
        <mujoco>
          <worldbody>
            <body><freejoint/><geom type="sphere" size="0.1" mass="1"/></body>
            <body><joint name="fl"/><geom type="sphere" size="0.1" mass="1"/></body>
            <body><joint name="fr"/><geom type="sphere" size="0.1" mass="1"/></body>
            <body><joint name="rl"/><geom type="sphere" size="0.1" mass="1"/></body>
            <body><joint name="rr"/><geom type="sphere" size="0.1" mass="1"/></body>
          </worldbody>
          <actuator>
            <motor joint="fl"/><motor joint="fr"/>
            <motor joint="rl"/><motor joint="rr"/>
          </actuator>
        </mujoco>
    """)
    data = mujoco.MjData(model)
    monkeypatch.setattr(simulation, "ensure_meshes", lambda: None)
    monkeypatch.setattr(
        mujoco, "MjModel", SimpleNamespace(from_xml_path=lambda _: model)
    )
    monkeypatch.setattr(mujoco, "MjData", lambda _: data)

    command = {"type": "INPUT", "id": "cmd_vel", "value": pa.array([1., 0., 0., 0., 0., 0.5])}
    node = MagicMock()
    node.__iter__.return_value = iter([{"type": "INPUT", "id": "other"}, command])
    monkeypatch.setattr(simulation, "Node", lambda *_: node)
    viewer = Mock()
    launch = Mock(return_value=nullcontext(viewer))
    monkeypatch.setattr(mujoco.viewer, "launch_passive", launch)
    if headless:
        monkeypatch.setenv("HEADLESS", "true")
    else:
        monkeypatch.delenv("HEADLESS", raising=False)

    simulation.main()

    assert data.time == pytest.approx(model.opt.timestep)
    left = (1.0 - 0.5 * 0.59 / 2) / 0.17775
    right = (1.0 + 0.5 * 0.59 / 2) / 0.17775
    assert data.ctrl.tolist() == pytest.approx([left, right, left, right])
    assert node.send_output.call_count == 2
    for call, name, expected in zip(
        node.send_output.call_args_list,
        ("position", "velocity"),
        (data.qpos[:3], data.qvel[:3]),
    ):
        assert call.args == (name,)
        assert call.kwargs["data"].type == pa.float64()
        assert call.kwargs["data"].to_pylist() == pytest.approx(expected.tolist())
        assert call.kwargs["metadata"] == {"type": name}
    if headless:
        launch.assert_not_called()
        viewer.sync.assert_not_called()
    else:
        launch.assert_called_once_with(model, data)
        viewer.sync.assert_called_once()


def test_husky_model_resource():
    from importlib.resources import files

    assert files("dora_mujoco_husky").joinpath("husky", "husky.xml").is_file()
