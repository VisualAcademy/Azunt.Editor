"""Check that locally packed RCL NuGet files ship editor static assets."""
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
packages = root / 'artifacts/packages'
for project, expected in {
    'Azunt.Editor': ('azunt-editor.js', 'azunt-editor.css'),
    'Azunt.Editor.Export': ('azunt-editor-export.js', 'azunt-editor-export.css'),
}.items():
    metadata = ElementTree.parse(root / 'src' / project / f'{project}.csproj')
    version = metadata.findtext('.//Version')
    package_name = f'{project}.{version}.nupkg'
    file = packages / package_name
    assert file.is_file(), f'Missing NuGet package: {file}'
    with ZipFile(file) as z:
        names = [name.lower() for name in z.namelist()]
        for item in expected:
            assert any(name.endswith('/' + item) for name in names), f'{item} not packed in {file}'
        assert any(name.endswith('/readme.md') or name == 'readme.md' for name in names), f'Readme not packed in {file}'
    print(f'PASS: {package_name} has bundled static assets and README')
