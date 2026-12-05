{
  description = "PsychoAnalyze: interactive data simulation and analysis for psychophysics";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

    pyproject-nix = {
      url = "github:pyproject-nix/pyproject.nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    uv2nix = {
      url = "github:pyproject-nix/uv2nix";
      inputs.pyproject-nix.follows = "pyproject-nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    pyproject-build-systems = {
      url = "github:pyproject-nix/build-system-pkgs";
      inputs.pyproject-nix.follows = "pyproject-nix";
      inputs.uv2nix.follows = "uv2nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      pyproject-nix,
      uv2nix,
      pyproject-build-systems,
    }:
    let
      inherit (nixpkgs) lib;
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "aarch64-darwin"
      ];
      forAllSystems = f: lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});

      # uv.lock is the single source of Python dependencies: every environment
      # below installs exactly the wheels it pins.
      workspace = uv2nix.lib.workspace.loadWorkspace { workspaceRoot = ./.; };
      overlay = workspace.mkPyprojectOverlay { sourcePreference = "wheel"; };

      # The supported Python versions (pyproject.toml's classifiers); the last
      # is the default.
      pythons = {
        py312 = "python312";
        py313 = "python313";
        py314 = "python314";
      };

      # Wheels link against libraries that PyPI leaves to the system. These
      # are optional and absent from a pip install too: numba falls back from
      # TBB to OpenMP threads, and marimo's keychain helper serves only the
      # editor's Copilot sign-in.
      optionalLibraries = _final: prev: {
        numba = prev.numba.overrideAttrs { autoPatchelfIgnoreMissingDeps = [ "libtbb.so.12" ]; };
        marimo = prev.marimo.overrideAttrs {
          autoPatchelfIgnoreMissingDeps = [
            "libglib-2.0.so.0"
            "libsecret-1.so.0"
          ];
        };
      };

      pythonSet =
        pkgs: python:
        (pkgs.callPackage pyproject-nix.build.packages { python = pkgs.${python}; }).overrideScope (
          lib.composeManyExtensions [
            pyproject-build-systems.overlays.wheel
            overlay
            optionalLibraries
          ]
        );

      # What the checks read: the repository without the files that only
      # configure Nix and CI, so editing those does not rerun every check.
      source =
        let
          root = ./.;
        in
        lib.fileset.toSource {
          inherit root;
          fileset = lib.fileset.difference root (
            lib.fileset.unions [
              ./flake.nix
              ./flake.lock
              ./.github
            ]
          );
        };

      perSystem =
        pkgs:
        let
          sets = lib.mapAttrs (_: pythonSet pkgs) pythons;
          default = sets.py314;
          # Every extra and dependency group, as `uv sync --all-extras` gives.
          env = set: set.mkVirtualEnv "psychoanalyze-env" workspace.deps.all;
          # The base install with only the dev tools, as `uv sync --no-extras`.
          minimalEnv = default.mkVirtualEnv "psychoanalyze-minimal-env" { psychoanalyze = [ "dev" ]; };

          # Runs `script` in a writable copy of the repository with `venv`
          # first on PATH; a script may write $out, and otherwise succeeding
          # creates it. PyTensor compiles C at run time, hence the C compiler
          # (runCommandCC); HOME takes its and Numba's caches.
          check =
            name:
            {
              venv ? env default,
              script,
            }:
            pkgs.runCommandCC "psychoanalyze-${name}" { nativeBuildInputs = [ venv ]; } ''
              cp -r ${source} repo
              chmod -R u+w repo
              cd repo
              export HOME=$TMPDIR MPLBACKEND=Agg
              ${script}
              [ -e $out ] || touch $out
            '';

          pytest = args: "pytest -p no:cacheprovider ${args}";
        in
        {
          packages = {
            default = default.mkVirtualEnv "psychoanalyze" workspace.deps.default;
            # The documentation site. Building it runs the examples, including
            # PyMC sampling and chart export.
            docs = check "docs" { script = "mkdocs build --strict --site-dir $out"; };
          };

          checks = {
            lint = check "lint" {
              script = ''
                ruff check
                ruff format --check
              '';
            };
            types = check "types" { script = "ty check"; };
            notebook = check "notebook" { script = "marimo check src/psychoanalyze/dashboard/app.py"; };
            tests-minimal = check "tests-minimal" {
              venv = minimalEnv;
              script = pytest ''-m "not slow and not bayes and not app"'';
            };
            tests-slow = check "tests-slow" { script = pytest "-m slow"; };
            # The package builds from source with its declared build backend.
            build = default.psychoanalyze;
          }
          // lib.mapAttrs' (
            name: set:
            lib.nameValuePair "tests-${name}" (
              check "tests-${name}" {
                venv = env set;
                script = pytest ''-m "not slow"'';
              }
            )
          ) sets;
        };
    in
    {
      packages = forAllSystems (pkgs: (perSystem pkgs).packages);

      checks = forAllSystems (
        pkgs:
        let
          system = perSystem pkgs;
        in
        system.checks // { docs = system.packages.docs; }
      );

      formatter = forAllSystems (pkgs: pkgs.nixfmt);
    };
}
