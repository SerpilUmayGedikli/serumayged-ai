# Future Compose Isolation Standard

Use a unique project name (`sgai-<service>-<environment>`), an explicitly named private network (`sgai_<service>_net`) and an explicitly named local volume (`sgai_<service>_data`). Each Compose file must set a project name and must never mark external volumes or networks unless a separately approved integration documents ownership.

Copy `.env.example` to `.env` only locally; populate secrets through an approved secret-management process. Keep datasets, model weights, checkpoints, logs, database data and generated artifacts outside Git. Before any future `compose up`, review ports, resource limits, healthchecks, image provenance, backups and the active Docker context.
