#!/bin/sh
# find-root.sh — project discovery for the vsdd-factory launcher.
# Sourced by py/launch.sh for both the hook and cli entries, so there is one
# implementation of "which factory project is this?".
#
# Sets, in the caller's shell:
#   FACTORY_ROOT     the project root, when a factory project was found
#   FACTORY_LEGACY   1, when only pre-1.0 factory state (.factory/STATE.md) was found
#   neither          when no factory project or legacy state was found
#
# The two variables are assignments only (SC2034): they are read by the script
# that sources this file, never here.
#
# Method (rewrite/design/hooks.md section 2.8), in shell and without starting
# any process: start at CLAUDE_PROJECT_DIR (or the working directory), and walk
# upwards testing for .factory/factory.toml at each directory. A session inside
# a linked worktree is covered by following the .git file to the main checkout.
# The walk stops below the user's home directory and the filesystem root, so a
# stray .factory/ there can never turn every project into a factory project.

# shellcheck disable=SC2034  # read by the sourcing script, not here
find_root() {
  FACTORY_ROOT=
  FACTORY_LEGACY=

  rf_cur="${CLAUDE_PROJECT_DIR:-$PWD}"
  # Absolute starts only: a relative or empty start means "not a factory project".
  case "$rf_cur" in /*) ;; *) return 0 ;; esac
  # Normalize trailing slashes, but keep "/".
  while :; do
    case "$rf_cur" in */) rf_cur="${rf_cur%/}" ;; *) break ;; esac
  done
  [ -n "$rf_cur" ] || rf_cur=/

  # The stop at the home directory compares strings, so compare against a copy
  # with trailing slashes stripped: a $HOME spelled with a trailing slash would
  # otherwise never match and adopt $HOME/.factory as a project root.
  rf_home="${HOME:-}"
  while :; do
    case "$rf_home" in */) rf_home="${rf_home%/}" ;; *) break ;; esac
  done

  while :; do
    # Home and the filesystem root are walked up to, never used as roots.
    case "$rf_cur" in
      "$rf_home"|"/") return 0 ;;
    esac

    if [ -f "$rf_cur/.factory/factory.toml" ]; then
      FACTORY_ROOT="$rf_cur"
      return 0
    fi

    # A linked worktree carries .git as a file: "gitdir: <main>/.git/worktrees/<name>".
    # Since git 2.48 the line may be relative ("gitdir: ../main/.git/worktrees/x",
    # worktree.useRelativePaths), so make it absolute against the worktree before
    # stripping the suffix; a relative path here would export a relative
    # FACTORY_ROOT that breaks as soon as the caller's cwd differs.
    # Also test the main checkout, once, without leaving the shell.
    if [ -f "$rf_cur/.git" ]; then
      rf_gd=
      # read blanks the variable at an end of file with no newline (a last
      # line git never delimits, which git itself still follows), so the
      # failed read keeps what it read and only an unreadable file stays
      # empty (the finding fix-git-forms-r2-C2-1).
      IFS= read -r rf_gd <"$rf_cur/.git" 2>/dev/null || :
      case "$rf_gd" in
        "gitdir: "*".git/worktrees/"*)
          rf_main="${rf_gd#gitdir: }"
          case "$rf_main" in
            /*) ;;
            *) rf_main="$rf_cur/$rf_main" ;;
          esac
          rf_main="${rf_main%%/.git/worktrees/*}"
          if [ -f "$rf_main/.factory/factory.toml" ]; then
            FACTORY_ROOT="$rf_main"
            return 0
          fi
          if [ -f "$rf_main/.factory/STATE.md" ]; then
            FACTORY_LEGACY=1
          fi
          ;;
      esac
    fi

    # Pre-1.0 state: recognised, so the briefing can name the migration step.
    if [ -f "$rf_cur/.factory/STATE.md" ]; then
      FACTORY_LEGACY=1
    fi

    # Move to the parent; "" means we were at "/", and "/" was handled above.
    rf_cur="${rf_cur%/*}"
    [ -n "$rf_cur" ] || rf_cur=/
  done
}

# find_unmounted — recognise the clone whose 1.0 state branch exists but is
# not mounted (P3OPS-23; plan widen/wave-2/status.md 3.7). Sets
# FACTORY_UNMOUNTED=1 when $1/.git is a directory and the state branch's ref
# exists in it — loose, or as a line of packed-refs — locally or on a remote
# the configuration names. A remote name that carries a backslash is skipped:
# the reader is a shell built-in, not git, and detect measures (5.4). Every
# loop is a built-in while read given up silently after 20,000 lines; the
# whole walk starts no process and reads no file but the two it names.

FU_STATE_BRANCH=factory-artifacts

find_unmounted() {
  FACTORY_UNMOUNTED=
  fu_d="$1"
  case "$fu_d" in
    */) fu_d="${fu_d%/}" ;;
  esac
  case "$fu_d" in /*) ;; *) return 0 ;; esac
  # Short cut ahead of the configuration-file check two lines below, which
  # returns for a .git file too, so dropping this -d test changes no answer
  # (the break B5 is an equivalent mutant;
  # tests/hooks/test_status_launcher.py::test_a_git_file_instead_of_a_directory_is_silent
  # holds the behaviour).
  [ -d "$fu_d/.git" ] || return 0
  fu_config="$fu_d/.git/config"
  [ -f "$fu_config" ] || return 0
  fu_packed="$fu_d/.git/packed-refs"

  # The branch at the local repository: loose, then packed.
  if [ -f "$fu_d/.git/refs/heads/$FU_STATE_BRANCH" ]; then
    FACTORY_UNMOUNTED=1
    return 0
  fi
  if _fu_packed_has "$fu_packed" "refs/heads/$FU_STATE_BRANCH"; then
    FACTORY_UNMOUNTED=1
    return 0
  fi

  # The branch on a named remote: loose, then packed, one remote at a time.
  fu_count=0
  while IFS= read -r fu_line; do
    fu_count=$((fu_count + 1))
    [ "$fu_count" -gt 20000 ] && break
    case "$fu_line" in
      "[remote \""*"\"]")
        fu_name=${fu_line#'[remote "'}
        fu_name=${fu_name%"\"]"}
        case "$fu_name" in
          *\\*) continue ;;
        esac
        [ -n "$fu_name" ] || continue
        if [ -f "$fu_d/.git/refs/remotes/$fu_name/$FU_STATE_BRANCH" ]; then
          FACTORY_UNMOUNTED=1
          return 0
        fi
        if _fu_packed_has "$fu_packed" "refs/remotes/$fu_name/$FU_STATE_BRANCH"; then
          FACTORY_UNMOUNTED=1
          return 0
        fi
        ;;
    esac
  done < "$fu_config"
}

_fu_packed_has() {
  # True when a line of $1 ends in " $2"; given up after 20,000 lines.
  [ -f "$1" ] || return 1
  fu_p_count=0
  while IFS= read -r fu_p_line; do
    fu_p_count=$((fu_p_count + 1))
    [ "$fu_p_count" -gt 20000 ] && return 1
    case "$fu_p_line" in
      *" $2") return 0 ;;
    esac
  done < "$1"
  return 1
}

find_root
