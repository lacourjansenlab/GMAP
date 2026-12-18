
# standard lib imports
import filecmp

# 3rd party imports
import pytest

# local imports
import GMAP.src.tools.cmd_interface as GM_ci
import GMAP.src.tools.coding_tools as GM_ct
import GMAP.src.programs.GEM as GEM

class MockTimer():
    def __init__(self,frame_update,start_loop=0):
        self.times = {"FrameUpdate": frame_update, "StartLoop": start_loop}

    def get_time(self,msg):
        return self.times[msg]

framenum = 5
test_data = [
    (5,5,2,3,1,False),
    (5,2,2,3,1,False),
    (5,3,2,3,1,False),
    (5,3,2,5,0,True)
]

@pytest.mark.parametrize("framenum,start_frame,batch_size,frame_update,time_limit,expected", test_data)
def test_early_stop(
    monkeypatch,
    framenum,
    start_frame,
    batch_size,
    frame_update,
    time_limit,
    expected):

    monkeypatch.setattr(GEM.GM_pt.Printer,"timer", MockTimer(frame_update=frame_update))
    run_pars = GM_ct.CustomClass(**{
        "start_frame": start_frame,
        "batch_size": batch_size,
        "time_limit": time_limit
    })

    output = GEM.early_stop(framenum, run_pars)
    assert output is expected

# Now, we also test whether the program can actually run.
@pytest.mark.nofiles
def test_if_runs(tmp_path):
    with open(tmp_path / "input_parameters.txt", "w") as fhand:
        fhand.write("output_directory  out\n")
        fhand.write("log_directory   out\n")
        fhand.write("number_frames   2\n")
    (tmp_path / "out").mkdir()

    GM_ci.cmd_interface([
        "GMAP", "GEM", "run",
        str((tmp_path / "input_parameters.txt").resolve())])


@pytest.mark.nofiles
def test_early_quit(tmp_path):
    with open(tmp_path / "input_parameters.txt", "w") as fhand:
        fhand.write("output_directory  out\n")
        fhand.write("log_directory   out\n")
    (tmp_path / "out").mkdir()
    GM_ci.cmd_interface([
        "GMAP", "GEM", "run",
        str((tmp_path / "input_parameters.txt").resolve()),
        "--number_frames", "25",
        "--batch_size", "10",
        "--time_limit", "0"
    ])

    with open(tmp_path / "out" / "log.log", encoding="utf-8") as fhand:
        for line in fhand:
            line = line.strip()
            if line.startswith("Frames treated"):
                assert line.split()[2] == "0-10"
            if line.startswith("Frames requested"):
                assert line.split()[2] == "0-25"
            if line.startswith("Frames available"):
                assert line.split()[2] == "0-51"


@pytest.mark.nofiles
def test_parallel_run(tmp_path):
    # make directories
    dir_onecore = tmp_path / "onecore"
    dir_onecore.mkdir()
    dir_twocore = tmp_path / "twocore"
    dir_twocore.mkdir()

    # Perform single core run
    with open(tmp_path / "input_parameters.txt", "w") as fhand:
        fhand.write("output_directory  onecore\n")
        fhand.write("log_directory   onecore\n")
        fhand.write("output_format    bin txt\n")
        fhand.write("output_data     ham dip ene pos dbp ram\n")
    GM_ci.cmd_interface([
        "GMAP", "GEM", "run",
        str((tmp_path / "input_parameters.txt").resolve())])

    # Perform parallel (2-)core run
    with open(tmp_path / "input_parameters.txt", "w") as fhand:
        fhand.write("output_directory  twocore\n")
        fhand.write("log_directory   twocore\n")
        fhand.write("output_format    bin txt\n")
        fhand.write("output_data     ham dip ene pos dbp ram\n")
    GM_ci.cmd_interface([
        "GMAP", "GEM", "run",
        str((tmp_path / "input_parameters.txt").resolve()),
        "-nc", "2"])

    with open(dir_onecore/"hamiltonian.txt") as fhand:
        one = fhand.readlines()
        print(one)
    with open(dir_twocore/"hamiltonian.txt") as fhand:
        two = fhand.readlines()
        print(two)

    print(type(one))
    print(len(one), len(two))
    print([line.split()[0] for line in one])
    print([line.split()[0] for line in two])

    for filename in [
        "hamiltonian", "dipoles", "energies", "positions", "doublepos",
        "raman_tensor"
    ]:
        for suffix in ["bin", "txt"]:
            assert filecmp.cmp(
                dir_onecore / (filename + "." + suffix),
                dir_twocore / (filename + "." + suffix),
                shallow=False
            )
