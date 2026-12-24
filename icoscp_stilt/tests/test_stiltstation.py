from typing import Any
import json
import pytest
from src.icoscp_stilt import stiltstation


def read_json(path: str) -> dict[Any, Any]:
    """Read dictionary from json file."""
    with open(file=path, mode='r') as json_handle:
        json_data = json.load(json_handle)
    return json_data


def exclude_geo_info(d: dict) -> dict:
    return {k: d[k] for k in set(list(d.keys())) - set('geoinfo')}


ZSF = read_json('tests/stiltstation-mock-data/station-metadata/ZSF.json')
HHHH = read_json('tests/stiltstation-mock-data/station-metadata/HHHH.json')
MED_1 = read_json('tests/stiltstation-mock-data/station-metadata/MED-1.json')

test_data = {
    'ZSF': {
        'full_json': ZSF,
        'geo_info': ZSF['ZSF']['geoinfo'],
        'no_geo_info': exclude_geo_info(ZSF)
    },
    'HHHH': {
        'full_json': HHHH,
        'geo_info': HHHH['HHHH']['geoinfo'],
        'no_geo_info': exclude_geo_info(HHHH)
    },
    'MED-1': {
        'full_json': MED_1,
        'geo_info': MED_1['MED-1']['geoinfo'],
        'no_geo_info': exclude_geo_info(MED_1)
    },
}


@pytest.mark.parametrize('ids, progress, expected', [
    (['ZSF'], False, test_data['ZSF']['full_json']),
    (['HHHH'], False, test_data['HHHH']['full_json']),
    (['XXX123'], False, {})
])
def test_get_stations(ids: list | None, progress: bool,
                      expected: dict[Any, Any]):
    res = stiltstation.__get_stations(ids, progress)
    assert res == expected


@pytest.mark.parametrize('ids, progress, expected', [
    (None, False, 4),
])
def test_get_all_stations(ids: list | None, progress: bool,
                          expected: dict[Any, Any]):
    """Test if all existing mock stations are returned."""
    res = len(stiltstation.__get_stations(ids, progress))
    assert res == expected


@pytest.mark.parametrize('ids, expected', [
    ('ZSF', ['ZSF']),
    ('hhhh', ['HHHH']),
    # ICOS id of the ZUR200 STILT station
    ('ZUE', ['ZUR200']),
    (['ZUE', 'HHHH'], ['HHHH', 'ZUR200']),
])
def test_find_id_assembles_only_requested(ids: str | list,
                                          expected: list[str],
                                          tmp_path, monkeypatch):
    """Test that find(id=...) does not cycle through all the stations."""
    station_info = tmp_path / 'station_info.csv'
    station_info.write_text(
        'STILT id,STILT name,ICOS id,ICOS height,Country\n'
        'HHHH,,,,IE\n'
        'ZSF,Zugspitze,ZSF,3.0,DE\n'
        'ZUR200,Zurich,ZUE,200,CH\n'
        'ZWO200,Zwolle,,,NL\n'
    )
    icos_stations = [
        stiltstation.StationLite(
            uri=f'http://meta.icos-cp.eu/resources/stations/AS_{icos_id}',
            id=icos_id, type_uri='', name=icos_id, country_code=country,
            lat=None, lon=None, elevation=None, geo_json=None,
            label=icos_id, comments=[]
        )
        for icos_id, country in [('ZSF', 'DE'), ('ZUE', 'CH')]
    ]
    assembled = []
    get_stn_info = stiltstation.get_stn_info

    def record_stn_info(loc, station_id, *args):
        assembled.append(station_id)
        return get_stn_info(loc, station_id, *args)

    monkeypatch.setattr(stiltstation, 'STILTINFO', station_info)
    monkeypatch.setattr(stiltstation.meta, 'list_stations',
                        lambda *_: icos_stations)
    monkeypatch.setattr(stiltstation, 'get_stn_info', record_stn_info)

    res = stiltstation.find(id=ids, progress=False)
    assert sorted(res) == expected
    assert sorted(assembled) == expected


@pytest.mark.parametrize('stn_info, expected', [
    (test_data['ZSF']['no_geo_info']['ZSF'], test_data['ZSF']['geo_info']),
    (test_data['HHHH']['no_geo_info']['HHHH'], test_data['HHHH']['geo_info']),
    (test_data['MED-1']['no_geo_info']['MED-1'], test_data['MED-1']['geo_info'])
])
def test_get_geo_info(stn_info: dict[Any, Any],
                      expected: dict[Any, Any] | bool):
    res = stiltstation.get_geo_info(stn_info)
    assert res == expected


@pytest.mark.parametrize('station_id, name, alt, expected', [
    ('ZSF', 'Zugspitze', 730, 'Zugspitze 730m'),
    ('MED-1', 'nan', 200, 'MED-1 200m'),
])
def test_station_name(station_id: str, name: str, alt: int, expected: str):
    res = stiltstation.__station_name(station_id, name, alt)
    assert res == expected
