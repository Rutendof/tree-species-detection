from miti.config import SPECIES, in_bbox


def test_species_list_has_20_unique_names():
    names = [s.name for s in SPECIES]
    assert len(names) == 20 and len(set(names)) == 20


def test_in_bbox_true_for_harare():
    assert in_bbox(31.05, -17.83)


def test_in_bbox_false_for_atlantic():
    assert not in_bbox(0.0, -20.0)
