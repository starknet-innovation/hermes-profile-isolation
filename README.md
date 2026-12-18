# Hermes profile isolation

One plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent), `hermes-profile-isolation`: on a Hermes that runs one assistant per profile, an assistant neither reads nor sends a file of another one, nor gives another one orders. Hermes's code is untouched: the plugin uses its documented plugin interfaces. It does one thing; our other plugins are separate repositories, so an agent takes only the ones it needs.

## What it does

Each assistant's terminal and files are in its own container, but Hermes's own tools and the sending of attachments work on the computer itself. A `pre_tool_call` hook blocks a tool call that names a path under Hermes's home that is not the assistant's own. A `transform_llm_output` hook takes such an attachment out of an answer. A scheduled job that would write to another assistant is blocked too. The profile named `admin` is left alone: enable the plugin for the profiles it should hold.

## Install

The repository is the plugin, so Hermes installs it from the repository itself:

```sh
hermes plugins install starknet-innovation/hermes-profile-isolation --enable
```

Remove it with `hermes plugins remove hermes-profile-isolation`. On a Hermes with several profiles, each profile lists the plugin in its own `plugins.enabled`.

The plugin carries a self check that needs no network and no model. Run it on the interpreter Hermes runs on, after installing:

```sh
python ~/.hermes/plugins/hermes-profile-isolation/check.py --source /path/to/hermes-agent
```

It exits 0 when this Hermes knows everything the plugin asks for. `--source` is only needed when Hermes's modules are not already importable.

## Update

```sh
hermes plugins update --yes
```

That pulls the tip of `main`, which is always the version to run. Keep the plugin at the root of its repository: `hermes plugins update --yes` skips a plugin that was installed from a folder of a repository. Hermes loads plugins when its process starts: a gateway that is already running needs a restart to pick up a plugin that was installed or changed.

## Tests

The tests need nothing beyond Python 3:

```sh
python3 -B -m unittest discover -s tests
```

## License

[MIT](LICENSE)
