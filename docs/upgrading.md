# Upgrading

## Updating

```bash
uv tool upgrade phiwer-factory
```

Not while a build runs: the build uses the installed copy.

## From claude-workflow, with the plugin 3.x or 4.x

Until 2026-12-30 the factory lived in [claude-workflow](https://github.com/phiwer/claude-workflow), beside a plugin with skills that it needed. Now it is a
repo of its own and needs no plugin. What to do:

1. **Install it from here**, over the old one:
   `uv tool install --force git+https://github.com/phiwer/software-factory`
2. **Design with `factory design <ID>`**, where you ran `/phiwer:wf-design`. Its session runs on Opus. It cannot create a
   Jira ticket, because it needs the ID to start.
3. **A `design` key of your own** in `.factory/config.json` names `/phiwer:wf-design`, which is gone. Remove the key, or
   write its `command` as under [Workers](../factory/README.md#3-workers).
4. **Set up a project with `factory init`**, where you ran `/phiwer:wf-init`. Projects that are set up already stay as they
   are, their specs, `.factory/` and `project-config.json` included.
5. **Remove the plugin**, unless you want its own workflow, or its `/phiwer:wf-discover`. It goes back to 2.x, which does not
   use the factory and has another spec format, so do not design a ticket of the factory with it.

## The key `setup`, from 0.17.0

A project may name a setup command in `.factory/config.json`, such as `"setup": "script/setup"`, which `factory start` and
`factory design` run in a ticket's worktree, so that its checks can run there at once. A project without the key needs no
change. Everyone who works in the repo needs 0.17.0 or later before the key is committed: an older factory refuses the whole
config because of the unknown key. Write the script and the key by hand, as in
[The setup of a worktree](../factory/README.md#the-setup-of-a-worktree).

## From older versions

[The guide of 2026-12-30](https://github.com/phiwer/software-factory/blob/0589421109d9e2dfdced8fe47aabb48d4fe4dd28/docs/upgrading.md)
has the steps between the plugin versions 3.0.0 and 4.7.0.
