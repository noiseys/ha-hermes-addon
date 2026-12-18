"""Run from the hermes-v1 checkout; no credentials required."""
import json
import re
import urllib.request
from pathlib import Path

TAG = r'v1\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)'
DIGEST = r'sha256:[a-f0-9]{64}'
BASE = 'FROM nousresearch/hermes-agent:'


def plan(docker, config, tag, digest):
    if not re.fullmatch(TAG, tag) or not re.fullmatch(DIGEST, digest):
        raise ValueError('Expected a stable 1.x tag and manifest digest')
    [match] = re.finditer('^' + BASE + f'({TAG})@({DIGEST})$', docker, re.M)
    old, pin = match.groups()
    [version] = re.findall(r'^version: ([0-9]+\.[0-9]+\.[0-9]+)$', config, re.M)
    if old == tag and pin == digest:
        return None
    if tuple(map(int, tag[1:].split('.'))) <= tuple(map(int, old[1:].split('.'))):
        raise ValueError('Rollback or changed digest on an existing tag: review manually')
    prefix, patch = version.rsplit('.', 1)
    return (docker[:match.start()] + BASE + tag + '@' + digest + docker[match.end():],
            re.sub(r'^version: .*$', f'version: {prefix}.{int(patch)+1}', config, count=1, flags=re.M))


def get(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.load(response)


def main():
    release = get('https://api.github.com/repos/NousResearch/hermes-agent/releases/latest')
    tag = release['tag_name']
    if release['draft'] or release['prerelease'] or not re.fullmatch(TAG, tag):
        raise ValueError('Latest release requires manual review')
    image = get('https://hub.docker.com/v2/repositories/nousresearch/hermes-agent/tags/' + tag)
    arches = {i['architecture'] for i in image['images'] if i['os'] == 'linux'}
    if image['name'] != tag or not {'amd64', 'arm64'} <= arches:
        raise ValueError('Missing image or platform')
    docker, config, log = map(Path, ['hermes/Dockerfile', 'hermes/config.yaml', 'hermes/CHANGELOG.md'])
    for path in (docker, config, log):
        if path.is_symlink() or not path.is_file() or path.parent.is_symlink():
            raise ValueError(path)
    changes = plan(docker.read_text(), config.read_text(), tag, image['digest'])
    if changes:
        text = log.read_text()
        if not text.startswith('# Changelog\n'):
            raise ValueError('Unexpected changelog format')
        version = next(line.split()[1] for line in changes[1].splitlines() if line.startswith('version: '))
        entry = f'\n## {version}\n\n- Hermes Agent [{tag}](https://github.com/NousResearch/hermes-agent/releases/tag/{tag})\n'
        docker.write_text(changes[0])
        config.write_text(changes[1])
        log.write_text(text.replace('# Changelog\n', '# Changelog\n' + entry, 1))
    print(tag)


if __name__ == '__main__':
    main()
