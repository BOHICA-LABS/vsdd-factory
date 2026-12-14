export const meta = {
  name: 'feature',
  description: 'Take a change request for an existing product: analyse the delta, choose the route, deliver the stories or evolve the specification',
  whenToUse: 'Run when a change request for the existing product is to be taken: a bug fix, an enhancement or an amendment of the approved specification.',
  phases: [
    { title: 'Survey' }, { title: 'Delta' }, { title: 'Stories' }, { title: 'Evolve' },
    { title: 'Checks' }, { title: 'Review' }, { title: 'Close' },
  ],
}
// >>> stamped:prelude
// workflow-lib/prelude.js — the shared code stamped into every workflow script. tools/build.py regenerates the two marked sub-blocks
// below (generated:tables, generated:schemas) from tests/lint/roster.toml and <plugin>/schemas/*.json, then copies this whole file
// between the ">>> stamped:prelude" markers of every workflow; the 400-line cap counts code lines alone;
// the two sub-blocks, comments and blanks are not counted.
// Top-level names introduced (everything else a script sees is a platform global): RUN, TOKEN_FLOOR, LIMIT_KEYS, applyLimits, safe,
//   shellWord, enc, parseArgs, stepSchema, made, brief, runSpike, step, gated, relay, lostKey, emptyOf, runStories, HARD, REACH, judge,
//   walled, advisoryWords, converge, holdoutFindings, JOB_COMMANDS, withStoppedWords, notOnPath, NOT_ON_PATH_SUMMARY; plus the generated constants
//   (CLOSE_RESERVE, TIER, ROLE, OVERRIDE and every S_* schema literal). Constraints (packaging.md 2.5): declarations only; no import/export; no clocks.

// >>> generated:tables
const TIER = {
  "planner": {
    "model": "fable",
    "effort": "xhigh"
  },
  "builder": {
    "model": "sonnet",
    "effort": "xhigh"
  },
  "reviewer": {
    "model": "opus",
    "effort": "xhigh"
  },
  "clerk": {
    "model": "sonnet",
    "effort": "low"
  }
};
const ROLE = {
  "product-owner": "planner",
  "architect": "planner",
  "ux-designer": "planner",
  "story-writer": "planner",
  "codebase-analyzer": "planner",
  "researcher": "planner",
  "spike-runner": "planner",
  "test-writer": "builder",
  "implementer": "builder",
  "verifier": "builder",
  "demo-recorder": "builder",
  "technical-writer": "builder",
  "devops": "builder",
  "adversary": "reviewer",
  "code-reviewer": "reviewer",
  "security-reviewer": "reviewer",
  "holdout-evaluator": "reviewer",
  "ui-reviewer": "reviewer",
  "scenario-reviewer": "reviewer",
  "clerk": "clerk"
};
// The only steps that run off their agent's tier (decision D5). step() consults it by "<workflow>/<stage>";
// a script cannot mark one of its own, and lint rejects any override the roster does not list.
const OVERRIDE = {
  "ingest/map": "builder",
  "ingest/analyze": "builder"
};
// The agent budget a run's close is held against, from V/config.py (D33-32).
const CLOSE_RESERVE = 30;
// <<< generated:tables

// >>> generated:schemas
const S_FINDING = {
  "type": "object",
  "properties": {
    "key": {
      "type": "string",
      "maxLength": 200,
      "description": "Stable identity, <category>:<path>:<symbol or clause>. The same defect has the same key in every pass."
    },
    "title": {
      "type": "string",
      "maxLength": 160
    },
    "severity": {
      "type": "string",
      "enum": [
        "critical",
        "high",
        "medium",
        "low"
      ]
    },
    "category": {
      "type": "string",
      "enum": [
        "spec-fidelity",
        "test",
        "code",
        "security",
        "integration",
        "performance",
        "accessibility",
        "ux",
        "docs",
        "spec",
        "traceability",
        "holdout",
        "formal",
        "coverage"
      ]
    },
    "scope": {
      "type": "string",
      "enum": [
        "unit",
        "integration",
        "system",
        "spec"
      ]
    },
    "owner": {
      "type": "string",
      "enum": [
        "product-owner",
        "architect",
        "ux-designer",
        "story-writer",
        "test-writer",
        "implementer",
        "verifier",
        "technical-writer",
        "devops",
        "codebase-analyzer",
        "demo-recorder"
      ],
      "description": "The roster agent that should fix it. Fixes are routed on this field."
    },
    "location": {
      "type": "object",
      "properties": {
        "path": {
          "type": "string",
          "description": "Relative to the root of the reviewed tree: the unit's worktree for a story, the integration worktree for a wave or a release, the project root for files under .factory/."
        },
        "line_start": {
          "type": "integer"
        },
        "line_end": {
          "type": "integer"
        },
        "quote": {
          "type": "string",
          "maxLength": 400
        }
      },
      "required": [
        "path"
      ]
    },
    "spec_ref": {
      "type": "string",
      "description": "Contract clause or acceptance criterion violated; empty if none."
    },
    "repro": {
      "type": "string",
      "maxLength": 800,
      "description": "Command or scenario that shows the defect; empty if none."
    },
    "observed": {
      "type": "string",
      "maxLength": 600
    },
    "expected": {
      "type": "string",
      "maxLength": 600
    },
    "suggestion": {
      "type": "string",
      "maxLength": 600
    },
    "confidence": {
      "type": "number",
      "minimum": 0,
      "maximum": 1
    }
  },
  "required": [
    "key",
    "title",
    "severity",
    "category",
    "scope",
    "owner",
    "location",
    "spec_ref",
    "repro",
    "observed",
    "expected"
  ]
};
const S_ARCHITECTURE_DATA = {
  "type": "object",
  "properties": {
    "clones_required": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "The external services to clone, named by the brief, the architecture or the task; empty when the product has no service to clone."
    },
    "port_candidates": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "The reference implementations to port from; empty when there is none."
    },
    "feasibility": {
      "type": "object",
      "properties": {
        "ok": {
          "type": "boolean"
        },
        "issues": {
          "type": "array"
        }
      }
    },
    "recommended": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "The recommended topology, one string such as topology: single."
    }
  },
  "required": [
    "clones_required",
    "port_candidates"
  ]
};
const S_GATE = {
  "type": "object",
  "properties": {
    "ok": {
      "type": "boolean",
      "description": "False when the command itself could not run."
    },
    "diff_patch": {
      "type": "string",
      "description": "Green and wave gates: path of the patch the gate wrote for the commit it measured. Given to the next reviewer."
    },
    "gate": {
      "type": "string"
    },
    "subject": {
      "type": "string"
    },
    "passed": {
      "type": "boolean"
    },
    "sha": {
      "type": "string",
      "description": "Commit the gate measured."
    },
    "evidence": {
      "type": "string",
      "description": "Path of the evidence record."
    },
    "metrics": {
      "type": "object",
      "properties": {
        "hand_commits": {
          "type": "array",
          "description": "The hand commits of the measured range (T-NOTICE), oldest first, at most 50.",
          "items": {
            "type": "object",
            "properties": {
              "commit": {
                "type": "string",
                "pattern": "^(?:[0-9a-f]{40}(?:[0-9a-f]{24})?)$",
                "description": "The commit id, 40 or 64 lowercase hex."
              },
              "author": {
                "type": "string",
                "description": "Name <email>, as git records it."
              },
              "subject": {
                "type": "string",
                "description": "Cut at 120 characters."
              },
              "files": {
                "type": "object",
                "description": "The changed paths by product path class; no class is other."
              },
              "patch": {
                "type": "string",
                "description": "The commit's hand.<12>.patch beside the gate's evidence."
              }
            },
            "required": [
              "commit",
              "author",
              "subject",
              "files",
              "patch"
            ]
          }
        },
        "hand_start": {
          "type": "string",
          "description": "The commit the measured range starts at."
        },
        "hand_more": {
          "type": "integer",
          "description": "The hand commits beyond the 50 listed; the item hand:more stands for them."
        }
      }
    },
    "failures": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 400
      },
      "maxItems": 20
    },
    "flaky": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Identities of inherited tests that failed and then passed when the gate ran the suite once more (the flaky rule of record:baseline). Copied into the unit's closure record."
    },
    "findings": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string",
            "maxLength": 200,
            "description": "Stable identity, <category>:<path>:<symbol or clause>. The same defect has the same key in every pass."
          },
          "title": {
            "type": "string",
            "maxLength": 160
          },
          "severity": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "category": {
            "type": "string",
            "enum": [
              "spec-fidelity",
              "test",
              "code",
              "security",
              "integration",
              "performance",
              "accessibility",
              "ux",
              "docs",
              "spec",
              "traceability",
              "holdout",
              "formal",
              "coverage"
            ]
          },
          "scope": {
            "type": "string",
            "enum": [
              "unit",
              "integration",
              "system",
              "spec"
            ]
          },
          "owner": {
            "type": "string",
            "enum": [
              "product-owner",
              "architect",
              "ux-designer",
              "story-writer",
              "test-writer",
              "implementer",
              "verifier",
              "technical-writer",
              "devops",
              "codebase-analyzer",
              "demo-recorder"
            ],
            "description": "The roster agent that should fix it. Fixes are routed on this field."
          },
          "location": {
            "type": "object",
            "properties": {
              "path": {
                "type": "string",
                "description": "Relative to the root of the reviewed tree: the unit's worktree for a story, the integration worktree for a wave or a release, the project root for files under .factory/."
              },
              "line_start": {
                "type": "integer"
              },
              "line_end": {
                "type": "integer"
              },
              "quote": {
                "type": "string",
                "maxLength": 400
              }
            },
            "required": [
              "path"
            ]
          },
          "spec_ref": {
            "type": "string",
            "description": "Contract clause or acceptance criterion violated; empty if none."
          },
          "repro": {
            "type": "string",
            "maxLength": 800,
            "description": "Command or scenario that shows the defect; empty if none."
          },
          "observed": {
            "type": "string",
            "maxLength": 600
          },
          "expected": {
            "type": "string",
            "maxLength": 600
          },
          "suggestion": {
            "type": "string",
            "maxLength": 600
          },
          "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          }
        },
        "required": [
          "key",
          "title",
          "severity",
          "category",
          "scope",
          "owner",
          "location",
          "spec_ref",
          "repro",
          "observed",
          "expected"
        ]
      }
    },
    "unit": {
      "type": "object",
      "description": "Only from vsdd gate plan --story, and always when it passes: the admitted story unit (section 2.10.8)."
    },
    "error": {
      "type": "string"
    },
    "test_output": {
      "type": "string",
      "description": "Green gate: path of the log holding every configured command's output (green.<sha12>.log). Empty when the gate wrote none."
    },
    "changed_files": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Green gate with --since: the files the range changed (vsdd.state.verdicts.changed_files, --no-renames); [] without --since."
    }
  },
  "required": [
    "ok",
    "gate",
    "subject",
    "passed",
    "sha",
    "evidence",
    "failures"
  ]
};
const S_PENDING_OUTPUT = {
  "type": "object",
  "properties": {
    "ok": {
      "type": "boolean",
      "description": "true while the job runs."
    },
    "state": {
      "type": "string",
      "enum": [
        "pending"
      ]
    },
    "retry": {
      "type": "string",
      "description": "The same command to run again."
    }
  },
  "required": [
    "ok",
    "state",
    "retry"
  ]
};
const S_REVIEW_DATA = {
  "type": "object",
  "properties": {
    "reviewed_sha": {
      "type": "string",
      "description": "The commit the pass reviewed."
    },
    "findings": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string",
            "maxLength": 200,
            "description": "Stable identity, <category>:<path>:<symbol or clause>. The same defect has the same key in every pass."
          },
          "title": {
            "type": "string",
            "maxLength": 160
          },
          "severity": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "category": {
            "type": "string",
            "enum": [
              "spec-fidelity",
              "test",
              "code",
              "security",
              "integration",
              "performance",
              "accessibility",
              "ux",
              "docs",
              "spec",
              "traceability",
              "holdout",
              "formal",
              "coverage"
            ]
          },
          "scope": {
            "type": "string",
            "enum": [
              "unit",
              "integration",
              "system",
              "spec"
            ]
          },
          "owner": {
            "type": "string",
            "enum": [
              "product-owner",
              "architect",
              "ux-designer",
              "story-writer",
              "test-writer",
              "implementer",
              "verifier",
              "technical-writer",
              "devops",
              "codebase-analyzer",
              "demo-recorder"
            ],
            "description": "The roster agent that should fix it. Fixes are routed on this field."
          },
          "location": {
            "type": "object",
            "properties": {
              "path": {
                "type": "string",
                "description": "Relative to the root of the reviewed tree: the unit's worktree for a story, the integration worktree for a wave or a release, the project root for files under .factory/."
              },
              "line_start": {
                "type": "integer"
              },
              "line_end": {
                "type": "integer"
              },
              "quote": {
                "type": "string",
                "maxLength": 400
              }
            },
            "required": [
              "path"
            ]
          },
          "spec_ref": {
            "type": "string",
            "description": "Contract clause or acceptance criterion violated; empty if none."
          },
          "repro": {
            "type": "string",
            "maxLength": 800,
            "description": "Command or scenario that shows the defect; empty if none."
          },
          "observed": {
            "type": "string",
            "maxLength": 600
          },
          "expected": {
            "type": "string",
            "maxLength": 600
          },
          "suggestion": {
            "type": "string",
            "maxLength": 600
          },
          "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          }
        },
        "required": [
          "key",
          "title",
          "severity",
          "category",
          "scope",
          "owner",
          "location",
          "spec_ref",
          "repro",
          "observed",
          "expected"
        ]
      }
    },
    "claim_checks": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string"
          },
          "outcome": {
            "type": "string",
            "enum": [
              "resolved",
              "not_resolved",
              "withdrawn"
            ]
          },
          "note": {
            "type": "string"
          }
        },
        "required": [
          "key",
          "outcome"
        ]
      }
    },
    "coverage": {
      "type": "array",
      "description": "One entry per review item. state is checked, not_checkable (the note is the reason) or skipped.",
      "items": {
        "type": "object",
        "properties": {
          "item": {
            "type": "string"
          },
          "state": {
            "type": "string",
            "enum": [
              "checked",
              "not_checkable",
              "skipped"
            ]
          },
          "note": {
            "type": "string",
            "description": "Required: the reason for the state, so a not_checkable item never stands unexplained."
          }
        },
        "required": [
          "item",
          "state",
          "note"
        ]
      }
    }
  },
  "required": [
    "reviewed_sha",
    "findings",
    "claim_checks",
    "coverage"
  ]
};
const S_CLAIM = {
  "type": "object",
  "properties": {
    "key": {
      "type": "string"
    },
    "path": {
      "type": "string",
      "description": "The location's path, for a claim that is not about a holdout finding."
    },
    "line_start": {
      "type": "integer"
    },
    "line_end": {
      "type": "integer"
    },
    "resolution": {
      "type": "string",
      "enum": [
        "fixed",
        "open",
        "disputed"
      ]
    },
    "commit": {
      "type": "string"
    }
  },
  "required": [
    "key",
    "resolution",
    "commit"
  ]
};
const S_FIX_DATA = {
  "type": "object",
  "properties": {
    "resolutions": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string"
          },
          "resolution": {
            "type": "string",
            "enum": [
              "fixed",
              "disputed"
            ]
          },
          "commit": {
            "type": "string"
          },
          "note": {
            "type": "string",
            "description": "Kept in the step record for the arbiter only; it never reaches the next reviewer."
          }
        },
        "required": [
          "key",
          "resolution"
        ]
      }
    }
  },
  "required": [
    "resolutions"
  ]
};
const S_RULING_DATA = {
  "type": "object",
  "properties": {
    "rulings": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string"
          },
          "ruling": {
            "type": "string",
            "enum": [
              "defect",
              "not_defect",
              "spec_gap"
            ]
          },
          "reason": {
            "type": "string"
          }
        },
        "required": [
          "key",
          "ruling",
          "reason"
        ]
      }
    }
  },
  "required": [
    "rulings"
  ]
};
const S_HOLDOUT_DATA = {
  "type": "object",
  "properties": {
    "scores": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "scenario": {
            "type": "string"
          },
          "satisfaction": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          },
          "must_pass": {
            "type": "boolean"
          },
          "ran": {
            "type": "boolean"
          }
        },
        "required": [
          "scenario",
          "satisfaction",
          "must_pass",
          "ran"
        ]
      }
    },
    "symptoms": {
      "type": "array",
      "description": "Observed and expected behaviour; no location and no scenario text.",
      "items": {
        "type": "object",
        "properties": {
          "scenario": {
            "type": "string"
          },
          "observed": {
            "type": "string"
          },
          "expected": {
            "type": "string"
          }
        },
        "required": [
          "scenario",
          "observed",
          "expected"
        ]
      }
    }
  },
  "required": [
    "scores",
    "symptoms"
  ]
};
const S_INTAKE_DATA = {
  "type": "object",
  "properties": {
    "covers": {
      "type": "array",
      "items": {
        "type": "string"
      }
    }
  },
  "required": [
    "covers"
  ]
};
const S_IMPLEMENT_DATA = {
  "type": "object",
  "properties": {
    "test_defects": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "path": {
            "type": "string",
            "description": "The test file, relative to the worktree."
          },
          "test": {
            "type": "string",
            "description": "The test's identity or name."
          },
          "reason": {
            "type": "string",
            "maxLength": 400
          }
        },
        "required": [
          "path",
          "test",
          "reason"
        ]
      }
    }
  },
  "required": [
    "test_defects"
  ]
};
const S_STORY_UNIT = {
  "type": "object",
  "properties": {
    "id": {
      "type": "string"
    },
    "position": {
      "type": "string",
      "enum": [
        "ready",
        "red",
        "green",
        "reviewed",
        "evidenced",
        "delivered"
      ],
      "description": "See topic:story-life."
    },
    "worktree": {
      "type": "string",
      "description": "Absolute path of the story's worktree."
    },
    "tree": {
      "type": "string",
      "description": "The root that finding paths are relative to."
    },
    "branch": {
      "type": "string"
    },
    "base": {
      "type": "string",
      "description": "The recorded commit the branch was cut from (topic:worktrees)."
    },
    "head": {
      "type": "string"
    },
    "story_path": {
      "type": "string"
    },
    "bcs": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Contract ids."
    },
    "bc_paths": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "The absolute project path of each id in bcs, in the same order; the empty string in the position of an id that derives to no project file (S5P-N11: a reviewer has no shell to resolve an id)."
    },
    "acs": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Acceptance criteria."
    },
    "conventions": {
      "type": "string",
      "description": "Absolute path of the project's conventions.md; empty when the project has none."
    },
    "demo_dir": {
      "type": "string",
      "description": "Absolute path of the story's demo evidence directory (.factory/demo/<cycle>/<story>); created by the demo step, not by the survey."
    },
    "criticality": {
      "type": "string",
      "enum": [
        "critical",
        "high",
        "medium",
        "low"
      ]
    },
    "kind": {
      "type": "string",
      "enum": [
        "feature",
        "fix",
        "port",
        "facade",
        "docs",
        "chore",
        "harness"
      ]
    },
    "tests_agent": {
      "type": "string",
      "description": "The agent of the story's tests stage, from its kind; empty when the kind has no tests stage."
    },
    "tests_method": {
      "type": "string",
      "description": "The story's resolved tests-stage method; empty when the kind has no tests stage."
    },
    "impl_agent": {
      "type": "string",
      "description": "The agent of the story's implement stage, from its kind."
    },
    "impl_method": {
      "type": "string",
      "description": "The story's resolved implement-stage method; empty when it has none."
    },
    "red_gate": {
      "type": "boolean",
      "description": "Whether the story's kind has a red gate (the story-kind row), so the gates expect a passing red record."
    },
    "repo": {
      "type": "string"
    },
    "security": {
      "type": "boolean"
    },
    "ui": {
      "type": "boolean"
    },
    "demo_required": {
      "type": "boolean"
    },
    "waived": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "guidance": {
      "type": "string"
    },
    "descope_notes": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 200
      },
      "description": "The one-line notices the unit carries for dependencies of its cycle a person descoped; empty where the story stands on no descoped dependency."
    },
    "deferred": {
      "type": "array",
      "items": {
        "type": "object"
      }
    },
    "diff_patch": {
      "type": "string",
      "description": "Path of the latest diff patch; empty before the first green gate."
    },
    "test_output": {
      "type": "string"
    },
    "review_rules": {
      "type": "string",
      "description": "Path of review-rules.md; empty when the project has none."
    },
    "dirty": {
      "type": "boolean"
    },
    "open_pr": {
      "type": "string"
    },
    "rounds_used": {
      "type": "integer",
      "minimum": 0
    },
    "blocked": {
      "type": "object",
      "properties": {
        "kind": {
          "type": "string"
        },
        "decision": {
          "type": "string"
        },
        "open": {
          "type": "boolean"
        }
      }
    },
    "fixes": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "For a fix story: the keys of the findings it answers."
    },
    "review_items": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Items beyond the acceptance criteria that a review accounts for; only `checked` counts (F-ITEMS). Empty while flags are not on."
    }
  },
  "required": [
    "id",
    "position",
    "worktree",
    "tree",
    "branch",
    "base",
    "head",
    "story_path",
    "bcs",
    "bc_paths",
    "acs",
    "conventions",
    "demo_dir",
    "criticality",
    "kind",
    "tests_agent",
    "tests_method",
    "impl_agent",
    "impl_method",
    "red_gate",
    "repo",
    "security",
    "ui",
    "demo_required",
    "waived",
    "guidance",
    "descope_notes",
    "deferred",
    "diff_patch",
    "test_output",
    "review_rules",
    "dirty",
    "open_pr",
    "rounds_used",
    "blocked",
    "fixes",
    "review_items"
  ]
};
const S_STORY_DRAFT_DATA = {
  "type": "object",
  "properties": {
    "units": {
      "type": "array",
      "description": "Story units in the shape section 2.10.8 fixes; the script passes each to runStories().",
      "items": {
        "type": "object"
      }
    }
  },
  "required": [
    "units"
  ]
};
const S_SPIKE_REQUEST = {
  "type": "object",
  "properties": {
    "question": {
      "type": "string",
      "maxLength": 400,
      "description": "One question an experiment can answer."
    },
    "why_blocking": {
      "type": "string",
      "maxLength": 400
    },
    "kind": {
      "type": "string",
      "enum": [
        "experiment",
        "research"
      ],
      "description": "experiment runs code; research reads documentation and sources. Both run in an isolated worktree, so every runner has its own working directory."
    },
    "method_hint": {
      "type": "string",
      "maxLength": 600
    },
    "ref": {
      "type": "string",
      "description": "Branch or commit to start from; empty means the commit the asking step left."
    },
    "done_when": {
      "type": "string",
      "maxLength": 300
    }
  },
  "required": [
    "question",
    "why_blocking",
    "kind"
  ]
};
const S_SPIKE_FINDING = {
  "type": "object",
  "properties": {
    "ledger_id": {
      "type": "string",
      "description": "Id returned by vsdd spike open; empty only when the runner returned nothing."
    },
    "question": {
      "type": "string"
    },
    "verdict": {
      "type": "string",
      "enum": [
        "confirmed",
        "refuted",
        "answered",
        "inconclusive",
        "refused"
      ],
      "description": "The spike ledger in the state design uses this same list."
    },
    "answer": {
      "type": "string",
      "maxLength": 1200
    },
    "method": {
      "type": "string",
      "maxLength": 800
    },
    "evidence": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 300
      },
      "maxItems": 10
    },
    "confidence": {
      "type": "number",
      "minimum": 0,
      "maximum": 1
    },
    "cached": {
      "type": "boolean",
      "description": "True when the ledger already held this answer and no experiment ran."
    },
    "artifacts": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Paths in the kept worktree, for reference only."
    },
    "follow_up": {
      "type": "string",
      "maxLength": 400
    }
  },
  "required": [
    "ledger_id",
    "question",
    "verdict",
    "answer",
    "method",
    "evidence",
    "confidence",
    "cached"
  ]
};
const S_STEP_RESULT = {
  "type": "object",
  "properties": {
    "step": {
      "type": "object",
      "description": "Identity given in the prompt, returned unchanged. The step record is stored under it.",
      "properties": {
        "run": {
          "type": "string"
        },
        "workflow": {
          "type": "string"
        },
        "name": {
          "type": "string"
        },
        "subject": {
          "type": "string"
        },
        "attempt": {
          "type": "integer",
          "minimum": 1
        },
        "method": {
          "type": "string",
          "description": "The method the step was given."
        },
        "loop": {
          "type": "integer",
          "minimum": 1,
          "description": "Review, fix and arbitrate steps only: the review loop of the unit within this run."
        },
        "pass": {
          "type": "integer",
          "minimum": 1,
          "description": "Review, fix and arbitrate steps only: the pass or round within the loop."
        }
      },
      "required": [
        "run",
        "workflow",
        "name",
        "subject",
        "attempt",
        "method"
      ]
    },
    "status": {
      "type": "string",
      "enum": [
        "done",
        "needs_spike",
        "blocked",
        "failed"
      ]
    },
    "summary": {
      "type": "string",
      "maxLength": 600
    },
    "head": {
      "type": "string",
      "description": "The commit the step's worktree is at when it returns. A step that ends with a gate returns that gate's sha, also when it committed nothing: gated() passes a gate only when its sha equals head. Empty when the step has no worktree, or no shell to read it."
    },
    "artifacts": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "maxItems": 50
    },
    "gates": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "ok": {
            "type": "boolean",
            "description": "False when the command itself could not run."
          },
          "diff_patch": {
            "type": "string",
            "description": "Green and wave gates: path of the patch the gate wrote for the commit it measured. Given to the next reviewer."
          },
          "gate": {
            "type": "string"
          },
          "subject": {
            "type": "string"
          },
          "passed": {
            "type": "boolean"
          },
          "sha": {
            "type": "string",
            "description": "Commit the gate measured."
          },
          "evidence": {
            "type": "string",
            "description": "Path of the evidence record."
          },
          "metrics": {
            "type": "object",
            "properties": {
              "hand_commits": {
                "type": "array",
                "description": "The hand commits of the measured range (T-NOTICE), oldest first, at most 50.",
                "items": {
                  "type": "object",
                  "properties": {
                    "commit": {
                      "type": "string",
                      "pattern": "^(?:[0-9a-f]{40}(?:[0-9a-f]{24})?)$",
                      "description": "The commit id, 40 or 64 lowercase hex."
                    },
                    "author": {
                      "type": "string",
                      "description": "Name <email>, as git records it."
                    },
                    "subject": {
                      "type": "string",
                      "description": "Cut at 120 characters."
                    },
                    "files": {
                      "type": "object",
                      "description": "The changed paths by product path class; no class is other."
                    },
                    "patch": {
                      "type": "string",
                      "description": "The commit's hand.<12>.patch beside the gate's evidence."
                    }
                  },
                  "required": [
                    "commit",
                    "author",
                    "subject",
                    "files",
                    "patch"
                  ]
                }
              },
              "hand_start": {
                "type": "string",
                "description": "The commit the measured range starts at."
              },
              "hand_more": {
                "type": "integer",
                "description": "The hand commits beyond the 50 listed; the item hand:more stands for them."
              }
            }
          },
          "failures": {
            "type": "array",
            "items": {
              "type": "string",
              "maxLength": 400
            },
            "maxItems": 20
          },
          "flaky": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Identities of inherited tests that failed and then passed when the gate ran the suite once more (the flaky rule of record:baseline). Copied into the unit's closure record."
          },
          "findings": {
            "type": "array",
            "items": {
              "type": "object",
              "properties": {
                "key": {
                  "type": "string",
                  "maxLength": 200,
                  "description": "Stable identity, <category>:<path>:<symbol or clause>. The same defect has the same key in every pass."
                },
                "title": {
                  "type": "string",
                  "maxLength": 160
                },
                "severity": {
                  "type": "string",
                  "enum": [
                    "critical",
                    "high",
                    "medium",
                    "low"
                  ]
                },
                "category": {
                  "type": "string",
                  "enum": [
                    "spec-fidelity",
                    "test",
                    "code",
                    "security",
                    "integration",
                    "performance",
                    "accessibility",
                    "ux",
                    "docs",
                    "spec",
                    "traceability",
                    "holdout",
                    "formal",
                    "coverage"
                  ]
                },
                "scope": {
                  "type": "string",
                  "enum": [
                    "unit",
                    "integration",
                    "system",
                    "spec"
                  ]
                },
                "owner": {
                  "type": "string",
                  "enum": [
                    "product-owner",
                    "architect",
                    "ux-designer",
                    "story-writer",
                    "test-writer",
                    "implementer",
                    "verifier",
                    "technical-writer",
                    "devops",
                    "codebase-analyzer",
                    "demo-recorder"
                  ],
                  "description": "The roster agent that should fix it. Fixes are routed on this field."
                },
                "location": {
                  "type": "object",
                  "properties": {
                    "path": {
                      "type": "string",
                      "description": "Relative to the root of the reviewed tree: the unit's worktree for a story, the integration worktree for a wave or a release, the project root for files under .factory/."
                    },
                    "line_start": {
                      "type": "integer"
                    },
                    "line_end": {
                      "type": "integer"
                    },
                    "quote": {
                      "type": "string",
                      "maxLength": 400
                    }
                  },
                  "required": [
                    "path"
                  ]
                },
                "spec_ref": {
                  "type": "string",
                  "description": "Contract clause or acceptance criterion violated; empty if none."
                },
                "repro": {
                  "type": "string",
                  "maxLength": 800,
                  "description": "Command or scenario that shows the defect; empty if none."
                },
                "observed": {
                  "type": "string",
                  "maxLength": 600
                },
                "expected": {
                  "type": "string",
                  "maxLength": 600
                },
                "suggestion": {
                  "type": "string",
                  "maxLength": 600
                },
                "confidence": {
                  "type": "number",
                  "minimum": 0,
                  "maximum": 1
                }
              },
              "required": [
                "key",
                "title",
                "severity",
                "category",
                "scope",
                "owner",
                "location",
                "spec_ref",
                "repro",
                "observed",
                "expected"
              ]
            }
          },
          "unit": {
            "type": "object",
            "description": "Only from vsdd gate plan --story, and always when it passes: the admitted story unit (section 2.10.8)."
          },
          "error": {
            "type": "string"
          },
          "test_output": {
            "type": "string",
            "description": "Green gate: path of the log holding every configured command's output (green.<sha12>.log). Empty when the gate wrote none."
          },
          "changed_files": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Green gate with --since: the files the range changed (vsdd.state.verdicts.changed_files, --no-renames); [] without --since."
          }
        },
        "required": [
          "ok",
          "gate",
          "subject",
          "passed",
          "sha",
          "evidence",
          "failures"
        ]
      }
    },
    "blocked": {
      "type": "object",
      "properties": {
        "kind": {
          "type": "string",
          "enum": [
            "spec_gap",
            "environment",
            "spike_limit",
            "gate",
            "agent_budget",
            "conflict",
            "reviewer_blocked",
            "other"
          ]
        },
        "reason": {
          "type": "string",
          "maxLength": 600
        },
        "question": {
          "type": "string",
          "maxLength": 400
        }
      },
      "required": [
        "kind",
        "reason"
      ]
    },
    "spike_request": {
      "type": "object",
      "properties": {
        "question": {
          "type": "string",
          "maxLength": 400,
          "description": "One question an experiment can answer."
        },
        "why_blocking": {
          "type": "string",
          "maxLength": 400
        },
        "kind": {
          "type": "string",
          "enum": [
            "experiment",
            "research"
          ],
          "description": "experiment runs code; research reads documentation and sources. Both run in an isolated worktree, so every runner has its own working directory."
        },
        "method_hint": {
          "type": "string",
          "maxLength": 600
        },
        "ref": {
          "type": "string",
          "description": "Branch or commit to start from; empty means the commit the asking step left."
        },
        "done_when": {
          "type": "string",
          "maxLength": 300
        }
      },
      "required": [
        "question",
        "why_blocking",
        "kind"
      ]
    },
    "data": {
      "type": "object",
      "description": "Step-specific payload; shapes in section 2.10.8. Required; it may be empty. Every field a script reads is required by that step's data schema."
    }
  },
  "required": [
    "step",
    "status",
    "summary",
    "head",
    "data"
  ]
};
const S_VERDICT = {
  "type": "object",
  "properties": {
    "perimeter": {
      "type": "string",
      "enum": [
        "spec",
        "plan",
        "story",
        "wave",
        "release"
      ]
    },
    "subject": {
      "type": "string"
    },
    "head": {
      "type": "string",
      "description": "Commit the last pass reviewed."
    },
    "passes": {
      "type": "integer",
      "minimum": 0
    },
    "outcome": {
      "type": "string",
      "enum": [
        "converged",
        "blocked",
        "failed"
      ]
    },
    "reason": {
      "type": "string",
      "enum": [
        "clean",
        "cap",
        "spec_gap",
        "no_result",
        "reviewer_blocked"
      ]
    },
    "rounds_used": {
      "type": "integer",
      "minimum": 0,
      "description": "Passes or rounds used across every run for this unit."
    },
    "blocking": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string",
            "maxLength": 200,
            "description": "Stable identity, <category>:<path>:<symbol or clause>. The same defect has the same key in every pass."
          },
          "title": {
            "type": "string",
            "maxLength": 160
          },
          "severity": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "category": {
            "type": "string",
            "enum": [
              "spec-fidelity",
              "test",
              "code",
              "security",
              "integration",
              "performance",
              "accessibility",
              "ux",
              "docs",
              "spec",
              "traceability",
              "holdout",
              "formal",
              "coverage"
            ]
          },
          "scope": {
            "type": "string",
            "enum": [
              "unit",
              "integration",
              "system",
              "spec"
            ]
          },
          "owner": {
            "type": "string",
            "enum": [
              "product-owner",
              "architect",
              "ux-designer",
              "story-writer",
              "test-writer",
              "implementer",
              "verifier",
              "technical-writer",
              "devops",
              "codebase-analyzer",
              "demo-recorder"
            ],
            "description": "The roster agent that should fix it. Fixes are routed on this field."
          },
          "location": {
            "type": "object",
            "properties": {
              "path": {
                "type": "string",
                "description": "Relative to the root of the reviewed tree: the unit's worktree for a story, the integration worktree for a wave or a release, the project root for files under .factory/."
              },
              "line_start": {
                "type": "integer"
              },
              "line_end": {
                "type": "integer"
              },
              "quote": {
                "type": "string",
                "maxLength": 400
              }
            },
            "required": [
              "path"
            ]
          },
          "spec_ref": {
            "type": "string",
            "description": "Contract clause or acceptance criterion violated; empty if none."
          },
          "repro": {
            "type": "string",
            "maxLength": 800,
            "description": "Command or scenario that shows the defect; empty if none."
          },
          "observed": {
            "type": "string",
            "maxLength": 600
          },
          "expected": {
            "type": "string",
            "maxLength": 600
          },
          "suggestion": {
            "type": "string",
            "maxLength": 600
          },
          "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          }
        },
        "required": [
          "key",
          "title",
          "severity",
          "category",
          "scope",
          "owner",
          "location",
          "spec_ref",
          "repro",
          "observed",
          "expected"
        ]
      }
    },
    "advisory": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string",
            "maxLength": 200,
            "description": "Stable identity, <category>:<path>:<symbol or clause>. The same defect has the same key in every pass."
          },
          "title": {
            "type": "string",
            "maxLength": 160
          },
          "severity": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "category": {
            "type": "string",
            "enum": [
              "spec-fidelity",
              "test",
              "code",
              "security",
              "integration",
              "performance",
              "accessibility",
              "ux",
              "docs",
              "spec",
              "traceability",
              "holdout",
              "formal",
              "coverage"
            ]
          },
          "scope": {
            "type": "string",
            "enum": [
              "unit",
              "integration",
              "system",
              "spec"
            ]
          },
          "owner": {
            "type": "string",
            "enum": [
              "product-owner",
              "architect",
              "ux-designer",
              "story-writer",
              "test-writer",
              "implementer",
              "verifier",
              "technical-writer",
              "devops",
              "codebase-analyzer",
              "demo-recorder"
            ],
            "description": "The roster agent that should fix it. Fixes are routed on this field."
          },
          "location": {
            "type": "object",
            "properties": {
              "path": {
                "type": "string",
                "description": "Relative to the root of the reviewed tree: the unit's worktree for a story, the integration worktree for a wave or a release, the project root for files under .factory/."
              },
              "line_start": {
                "type": "integer"
              },
              "line_end": {
                "type": "integer"
              },
              "quote": {
                "type": "string",
                "maxLength": 400
              }
            },
            "required": [
              "path"
            ]
          },
          "spec_ref": {
            "type": "string",
            "description": "Contract clause or acceptance criterion violated; empty if none."
          },
          "repro": {
            "type": "string",
            "maxLength": 800,
            "description": "Command or scenario that shows the defect; empty if none."
          },
          "observed": {
            "type": "string",
            "maxLength": 600
          },
          "expected": {
            "type": "string",
            "maxLength": 600
          },
          "suggestion": {
            "type": "string",
            "maxLength": 600
          },
          "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          }
        },
        "required": [
          "key",
          "title",
          "severity",
          "category",
          "scope",
          "owner",
          "location",
          "spec_ref",
          "repro",
          "observed",
          "expected"
        ]
      }
    },
    "deferred": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string",
            "maxLength": 200,
            "description": "Stable identity, <category>:<path>:<symbol or clause>. The same defect has the same key in every pass."
          },
          "title": {
            "type": "string",
            "maxLength": 160
          },
          "severity": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "category": {
            "type": "string",
            "enum": [
              "spec-fidelity",
              "test",
              "code",
              "security",
              "integration",
              "performance",
              "accessibility",
              "ux",
              "docs",
              "spec",
              "traceability",
              "holdout",
              "formal",
              "coverage"
            ]
          },
          "scope": {
            "type": "string",
            "enum": [
              "unit",
              "integration",
              "system",
              "spec"
            ]
          },
          "owner": {
            "type": "string",
            "enum": [
              "product-owner",
              "architect",
              "ux-designer",
              "story-writer",
              "test-writer",
              "implementer",
              "verifier",
              "technical-writer",
              "devops",
              "codebase-analyzer",
              "demo-recorder"
            ],
            "description": "The roster agent that should fix it. Fixes are routed on this field."
          },
          "location": {
            "type": "object",
            "properties": {
              "path": {
                "type": "string",
                "description": "Relative to the root of the reviewed tree: the unit's worktree for a story, the integration worktree for a wave or a release, the project root for files under .factory/."
              },
              "line_start": {
                "type": "integer"
              },
              "line_end": {
                "type": "integer"
              },
              "quote": {
                "type": "string",
                "maxLength": 400
              }
            },
            "required": [
              "path"
            ]
          },
          "spec_ref": {
            "type": "string",
            "description": "Contract clause or acceptance criterion violated; empty if none."
          },
          "repro": {
            "type": "string",
            "maxLength": 800,
            "description": "Command or scenario that shows the defect; empty if none."
          },
          "observed": {
            "type": "string",
            "maxLength": 600
          },
          "expected": {
            "type": "string",
            "maxLength": 600
          },
          "suggestion": {
            "type": "string",
            "maxLength": 600
          },
          "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          }
        },
        "required": [
          "key",
          "title",
          "severity",
          "category",
          "scope",
          "owner",
          "location",
          "spec_ref",
          "repro",
          "observed",
          "expected"
        ]
      }
    },
    "dismissed": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string"
          },
          "by": {
            "type": "string",
            "enum": [
              "reviewer",
              "arbiter",
              "human"
            ]
          },
          "reason": {
            "type": "string"
          }
        },
        "required": [
          "key",
          "by",
          "reason"
        ]
      }
    },
    "coverage_missing": {
      "type": "array",
      "items": {
        "type": "string"
      }
    }
  },
  "required": [
    "perimeter",
    "subject",
    "head",
    "passes",
    "outcome",
    "reason",
    "blocking",
    "advisory",
    "deferred",
    "dismissed",
    "coverage_missing"
  ]
};
const S_WORKFLOW_RESULT = {
  "type": "object",
  "properties": {
    "workflow": {
      "type": "string"
    },
    "subject": {
      "type": "string"
    },
    "status": {
      "type": "string",
      "enum": [
        "",
        "done",
        "partial",
        "needs_human",
        "blocked",
        "failed"
      ],
      "description": "Empty when the command itself could not run."
    },
    "summary": {
      "type": "string",
      "maxLength": 600
    },
    "progress": {
      "type": "boolean",
      "description": "False when the run changed nothing on disk."
    },
    "decisions": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": {
            "type": "string"
          },
          "kind": {
            "type": "string"
          },
          "summary": {
            "type": "string"
          }
        },
        "required": [
          "id",
          "kind",
          "summary"
        ]
      }
    },
    "next": {
      "type": "object",
      "properties": {
        "kind": {
          "type": "string",
          "enum": [
            "",
            "workflow",
            "human",
            "done"
          ]
        },
        "command": {
          "type": "string"
        },
        "args": {
          "type": "object"
        }
      },
      "required": [
        "kind"
      ]
    },
    "counts": {
      "type": "object",
      "properties": {
        "agents": {
          "type": "integer"
        },
        "spikes": {
          "type": "integer"
        }
      }
    }
  },
  "required": [
    "workflow",
    "subject",
    "status",
    "summary"
  ]
};
const S_SURVEY = {
  "type": "object",
  "properties": {
    "ok": {
      "type": "boolean"
    },
    "error": {
      "type": "string",
      "description": "One line; empty when ok."
    },
    "run_id": {
      "type": "string"
    },
    "workflow": {
      "type": "string"
    },
    "subject": {
      "type": "string"
    },
    "cycle": {
      "type": "string"
    },
    "scope": {
      "type": "string",
      "enum": [
        "",
        "full",
        "delta"
      ]
    },
    "project_dir": {
      "type": "string"
    },
    "plugin_root": {
      "type": "string"
    },
    "head": {
      "type": "string"
    },
    "preconditions": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "name": {
            "type": "string"
          },
          "met": {
            "type": "boolean"
          },
          "detail": {
            "type": "string"
          }
        },
        "required": [
          "name",
          "met",
          "detail"
        ]
      }
    },
    "done": {
      "type": "array",
      "description": "The stage names recorded as done.",
      "items": {
        "type": "string"
      }
    },
    "units": {
      "type": "array",
      "description": "The units and their positions; story units carry the fields of story-unit.schema.json.",
      "items": {
        "type": "object",
        "properties": {
          "id": {
            "type": "string"
          },
          "position": {
            "type": "string",
            "enum": [
              "ready",
              "red",
              "green",
              "reviewed",
              "evidenced",
              "delivered"
            ],
            "description": "See topic:story-life."
          },
          "worktree": {
            "type": "string",
            "description": "Absolute path of the story's worktree."
          },
          "tree": {
            "type": "string",
            "description": "The root that finding paths are relative to."
          },
          "branch": {
            "type": "string"
          },
          "base": {
            "type": "string",
            "description": "The recorded commit the branch was cut from (topic:worktrees)."
          },
          "head": {
            "type": "string"
          },
          "story_path": {
            "type": "string"
          },
          "bcs": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Contract ids."
          },
          "bc_paths": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "The absolute project path of each id in bcs, in the same order; the empty string in the position of an id that derives to no project file (S5P-N11: a reviewer has no shell to resolve an id)."
          },
          "acs": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Acceptance criteria."
          },
          "conventions": {
            "type": "string",
            "description": "Absolute path of the project's conventions.md; empty when the project has none."
          },
          "demo_dir": {
            "type": "string",
            "description": "Absolute path of the story's demo evidence directory (.factory/demo/<cycle>/<story>); created by the demo step, not by the survey."
          },
          "criticality": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "kind": {
            "type": "string",
            "enum": [
              "feature",
              "fix",
              "port",
              "facade",
              "docs",
              "chore",
              "harness"
            ]
          },
          "tests_agent": {
            "type": "string",
            "description": "The agent of the story's tests stage, from its kind; empty when the kind has no tests stage."
          },
          "tests_method": {
            "type": "string",
            "description": "The story's resolved tests-stage method; empty when the kind has no tests stage."
          },
          "impl_agent": {
            "type": "string",
            "description": "The agent of the story's implement stage, from its kind."
          },
          "impl_method": {
            "type": "string",
            "description": "The story's resolved implement-stage method; empty when it has none."
          },
          "red_gate": {
            "type": "boolean",
            "description": "Whether the story's kind has a red gate (the story-kind row), so the gates expect a passing red record."
          },
          "repo": {
            "type": "string"
          },
          "security": {
            "type": "boolean"
          },
          "ui": {
            "type": "boolean"
          },
          "demo_required": {
            "type": "boolean"
          },
          "waived": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "guidance": {
            "type": "string"
          },
          "descope_notes": {
            "type": "array",
            "items": {
              "type": "string",
              "maxLength": 200
            },
            "description": "The one-line notices the unit carries for dependencies of its cycle a person descoped; empty where the story stands on no descoped dependency."
          },
          "deferred": {
            "type": "array",
            "items": {
              "type": "object"
            }
          },
          "diff_patch": {
            "type": "string",
            "description": "Path of the latest diff patch; empty before the first green gate."
          },
          "test_output": {
            "type": "string"
          },
          "review_rules": {
            "type": "string",
            "description": "Path of review-rules.md; empty when the project has none."
          },
          "dirty": {
            "type": "boolean"
          },
          "open_pr": {
            "type": "string"
          },
          "rounds_used": {
            "type": "integer",
            "minimum": 0
          },
          "blocked": {
            "type": "object",
            "properties": {
              "kind": {
                "type": "string"
              },
              "decision": {
                "type": "string"
              },
              "open": {
                "type": "boolean"
              }
            }
          },
          "fixes": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "For a fix story: the keys of the findings it answers."
          },
          "review_items": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Items beyond the acceptance criteria that a review accounts for; only `checked` counts (F-ITEMS). Empty while flags are not on."
          }
        },
        "required": [
          "id",
          "position",
          "worktree",
          "tree",
          "branch",
          "base",
          "head",
          "story_path",
          "bcs",
          "bc_paths",
          "acs",
          "conventions",
          "demo_dir",
          "criticality",
          "kind",
          "tests_agent",
          "tests_method",
          "impl_agent",
          "impl_method",
          "red_gate",
          "repo",
          "security",
          "ui",
          "demo_required",
          "waived",
          "guidance",
          "descope_notes",
          "deferred",
          "diff_patch",
          "test_output",
          "review_rules",
          "dirty",
          "open_pr",
          "rounds_used",
          "blocked",
          "fixes",
          "review_items"
        ]
      }
    },
    "config": {
      "type": "object",
      "description": "The configuration values a run needs: tier_override (an object with model and effort, or null), review_rules, holdout with its three thresholds (topic:holdout-findings), notes, revise, guidance, and frame (a workflow's own values). Every member is required: the clerk's relay can lose none without the loss named (ORCH-205). Empty when the survey refused; a queued feature request prints it whole.",
      "properties": {
        "tier_override": {
          "oneOf": [
            {
              "type": "null"
            },
            {
              "type": "object",
              "properties": {
                "model": {
                  "type": "string"
                },
                "effort": {
                  "type": "string"
                }
              },
              "required": [
                "model",
                "effort"
              ]
            }
          ],
          "description": "The tier every step after the survey takes; null is the roster's own tiers. Every member is required: a refusal prints their empty values (null, empty string, three zero thresholds)."
        },
        "review_rules": {
          "type": "string",
          "description": "The path of review-rules.md; empty when the project has none."
        },
        "holdout": {
          "type": "object",
          "description": "The thresholds holdoutFindings() needs, each a ratio from 0 to 1.",
          "properties": {
            "mean_min": {
              "type": "number",
              "minimum": 0,
              "maximum": 1
            },
            "must_pass_min": {
              "type": "number",
              "minimum": 0,
              "maximum": 1
            },
            "stddev_max": {
              "type": "number",
              "minimum": 0,
              "maximum": 1
            }
          },
          "required": [
            "mean_min",
            "must_pass_min",
            "stddev_max"
          ]
        },
        "notes": {
          "type": "array",
          "items": {
            "type": "string"
          },
          "description": "What the survey notes beyond the fields; empty when it has nothing to note."
        },
        "revise": {
          "type": "object",
          "description": "A person's settled direction (stage, note); the empty object when none stands."
        },
        "guidance": {
          "type": "string",
          "description": "The run's free text; empty when none was typed."
        },
        "frame": {
          "type": "object",
          "description": "The workflow's own values (decision D5 of commands/survey.md); the empty object where the frame has none."
        }
      },
      "required": [
        "tier_override",
        "review_rules",
        "holdout",
        "notes",
        "revise",
        "guidance",
        "frame"
      ]
    },
    "limits": {
      "type": "object",
      "description": "Under the prelude's names (see tables/limits.toml); an unknown key fails the run. With team use on, stories_per_run is the batch the claim row took, and the limit the script's first runStories() call reads."
    },
    "elsewhere": {
      "type": "array",
      "items": {
        "type": "object"
      },
      "description": "Team use: the stories of the batch another clone holds, each {story, holder, at}. Empty with team use off and where a survey ends before its answer."
    },
    "hand_commits": {
      "type": "array",
      "items": {
        "type": "object"
      },
      "description": "Team use: the hand commits the run noticed on the target branch; written with team-records (D33-5). Empty with team use off."
    },
    "spikes_used": {
      "type": "integer",
      "minimum": 0
    },
    "leftovers": {
      "type": "array",
      "description": "The unrecorded files of an earlier attempt that the opening survey row set aside under .factory/local/leftovers, which the state repository never commits (ORCH-182). Empty when nothing was moved; each entry names the path the file had and the path it has.",
      "items": {
        "type": "object",
        "properties": {
          "from": {
            "type": "string"
          },
          "to": {
            "type": "string"
          }
        },
        "required": [
          "from",
          "to"
        ]
      }
    },
    "rounds_used": {
      "type": "integer",
      "minimum": 0,
      "description": "Wave and verify: rounds this unit used in earlier runs."
    },
    "decisions": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Ids of the open and settled decisions."
    },
    "waived": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "next": {
      "type": "object",
      "properties": {
        "kind": {
          "type": "string",
          "enum": [
            "",
            "workflow",
            "human",
            "done"
          ]
        },
        "command": {
          "type": "string"
        },
        "args": {
          "type": "object"
        }
      },
      "required": [
        "kind"
      ]
    }
  },
  "required": [
    "ok",
    "error",
    "run_id",
    "workflow",
    "subject",
    "cycle",
    "scope",
    "project_dir",
    "plugin_root",
    "head",
    "preconditions",
    "done",
    "units",
    "config",
    "limits",
    "leftovers",
    "spikes_used",
    "rounds_used",
    "decisions",
    "waived",
    "next",
    "elsewhere",
    "hand_commits"
  ]
};
const S_CLOSE = {
  "type": "object",
  "properties": {
    "ok": {
      "type": "boolean"
    },
    "error": {
      "type": "string",
      "description": "One line; empty when ok."
    },
    "status": {
      "type": "string",
      "enum": [
        "",
        "done",
        "partial",
        "needs_human",
        "blocked",
        "failed"
      ],
      "description": "Empty when the command itself could not run."
    },
    "progress": {
      "type": "boolean",
      "description": "False when the run changed nothing on disk."
    },
    "sync": {
      "oneOf": [
        {
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "description": "Team use: the outcome of the sync that carried the team's records; null while team use is off or nothing was owed (D33-5, team-records)."
    },
    "not_pushed": {
      "type": "array",
      "items": {
        "type": "object"
      },
      "description": "Team use: the work the checkpoint could not push, with its reason (D33-5, team-records). Empty with team use off."
    },
    "uncommitted": {
      "type": "array",
      "items": {
        "type": "object"
      },
      "description": "Team use: the uncommitted work the checkpoint left standing (D33-5, team-records). Empty with team use off."
    },
    "decisions": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": {
            "type": "string"
          },
          "kind": {
            "type": "string"
          },
          "summary": {
            "type": "string"
          }
        },
        "required": [
          "id",
          "kind",
          "summary"
        ]
      }
    },
    "next": {
      "type": "object",
      "properties": {
        "kind": {
          "type": "string",
          "enum": [
            "",
            "workflow",
            "human",
            "done"
          ]
        },
        "command": {
          "type": "string"
        },
        "args": {
          "type": "object"
        }
      },
      "required": [
        "kind"
      ]
    }
  },
  "required": [
    "ok",
    "error",
    "status",
    "progress",
    "decisions",
    "next",
    "sync",
    "not_pushed",
    "uncommitted"
  ]
};
const S_DELIVERY = {
  "type": "object",
  "properties": {
    "ok": {
      "type": "boolean",
      "description": "False only when the command did not reach an actionable state. The per-state ok list is defined once in the story-deliver command spec (rewrite/spec/commands/story-deliver.md)."
    },
    "error": {
      "type": "string",
      "description": "One line a person can act on; empty when ok."
    },
    "state": {
      "type": "string",
      "enum": [
        "",
        "merged",
        "awaiting_merge",
        "queued",
        "ci_failed",
        "conflict",
        "review_stale",
        "refused",
        "checkout_dirty"
      ],
      "description": "Empty only when the command itself could not run."
    },
    "pr": {
      "type": "string",
      "description": "The pull request link; empty in local mode."
    },
    "merged_sha": {
      "type": "string"
    },
    "detail": {
      "type": "string",
      "description": "What failed, for the repair step."
    },
    "reviewed_sha": {
      "type": "string",
      "description": "The commit the converged verdict covers."
    },
    "changed_files": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "The files changed from reviewed_sha to the delivered head; after a repair, the list the scoped review is accountable for."
    },
    "diff_patch": {
      "type": "string",
      "description": "The patch from reviewed_sha to the head, for the scoped review after a repair."
    },
    "needs_person": {
      "type": "string",
      "enum": [
        "",
        "protected_path",
        "dependency",
        "configured"
      ]
    },
    "hand_items": {
      "type": "array",
      "items": {
        "type": "string",
        "pattern": "^(?:hand:[0-9a-f]{12})$"
      },
      "description": "The hand:<12 hex> items the delivery's answer names when its state is conflict, ci_failed or review_stale: the commits the story's head holds (RT P2)."
    }
  },
  "required": [
    "ok",
    "error",
    "state",
    "pr",
    "merged_sha",
    "detail",
    "reviewed_sha",
    "changed_files",
    "diff_patch",
    "needs_person",
    "hand_items"
  ]
};
const S_WAVE_GATE = {
  "type": "object",
  "properties": {
    "ok": {
      "type": "boolean",
      "description": "False when the command itself could not run."
    },
    "diff_patch": {
      "type": "string",
      "description": "Path of the patch the wave gate measured, for the next reviewer."
    },
    "gate": {
      "type": "string"
    },
    "subject": {
      "type": "string"
    },
    "passed": {
      "type": "boolean"
    },
    "sha": {
      "type": "string",
      "description": "Commit the gate measured."
    },
    "evidence": {
      "type": "string",
      "description": "Path of the evidence record."
    },
    "metrics": {
      "type": "object",
      "properties": {
        "hand_commits": {
          "type": "array",
          "description": "The hand commits of the measured range (T-NOTICE), oldest first, at most 50.",
          "items": {
            "type": "object",
            "properties": {
              "commit": {
                "type": "string",
                "pattern": "^(?:[0-9a-f]{40}(?:[0-9a-f]{24})?)$",
                "description": "The commit id, 40 or 64 lowercase hex."
              },
              "author": {
                "type": "string",
                "description": "Name <email>, as git records it."
              },
              "subject": {
                "type": "string",
                "description": "Cut at 120 characters."
              },
              "files": {
                "type": "object",
                "description": "The changed paths by product path class; no class is other."
              },
              "patch": {
                "type": "string",
                "description": "The commit's hand.<12>.patch beside the gate's evidence."
              }
            },
            "required": [
              "commit",
              "author",
              "subject",
              "files",
              "patch"
            ]
          }
        },
        "hand_start": {
          "type": "string",
          "description": "The commit the measured range starts at."
        },
        "hand_more": {
          "type": "integer",
          "description": "The hand commits beyond the 50 listed; the item hand:more stands for them."
        }
      }
    },
    "failures": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 400
      },
      "maxItems": 20
    },
    "flaky": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Identities of inherited tests that failed and then passed when the gate ran the suite once more (the flaky rule of record:baseline). Copied into the unit's closure record."
    },
    "findings": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string",
            "maxLength": 200,
            "description": "Stable identity, <category>:<path>:<symbol or clause>. The same defect has the same key in every pass."
          },
          "title": {
            "type": "string",
            "maxLength": 160
          },
          "severity": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "category": {
            "type": "string",
            "enum": [
              "spec-fidelity",
              "test",
              "code",
              "security",
              "integration",
              "performance",
              "accessibility",
              "ux",
              "docs",
              "spec",
              "traceability",
              "holdout",
              "formal",
              "coverage"
            ]
          },
          "scope": {
            "type": "string",
            "enum": [
              "unit",
              "integration",
              "system",
              "spec"
            ]
          },
          "owner": {
            "type": "string",
            "enum": [
              "product-owner",
              "architect",
              "ux-designer",
              "story-writer",
              "test-writer",
              "implementer",
              "verifier",
              "technical-writer",
              "devops",
              "codebase-analyzer",
              "demo-recorder"
            ],
            "description": "The roster agent that should fix it. Fixes are routed on this field."
          },
          "location": {
            "type": "object",
            "properties": {
              "path": {
                "type": "string",
                "description": "Relative to the root of the reviewed tree: the unit's worktree for a story, the integration worktree for a wave or a release, the project root for files under .factory/."
              },
              "line_start": {
                "type": "integer"
              },
              "line_end": {
                "type": "integer"
              },
              "quote": {
                "type": "string",
                "maxLength": 400
              }
            },
            "required": [
              "path"
            ]
          },
          "spec_ref": {
            "type": "string",
            "description": "Contract clause or acceptance criterion violated; empty if none."
          },
          "repro": {
            "type": "string",
            "maxLength": 800,
            "description": "Command or scenario that shows the defect; empty if none."
          },
          "observed": {
            "type": "string",
            "maxLength": 600
          },
          "expected": {
            "type": "string",
            "maxLength": 600
          },
          "suggestion": {
            "type": "string",
            "maxLength": 600
          },
          "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          }
        },
        "required": [
          "key",
          "title",
          "severity",
          "category",
          "scope",
          "owner",
          "location",
          "spec_ref",
          "repro",
          "observed",
          "expected"
        ]
      }
    },
    "unit": {
      "type": "object",
      "description": "Only from vsdd gate plan --story, and always when it passes: the admitted story unit (section 2.10.8)."
    },
    "error": {
      "type": "string"
    },
    "pending": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Ids of the stories that still block the gate; empty when none does."
    },
    "worktree": {
      "type": "string",
      "description": "The integration worktree the wave was measured in."
    },
    "base": {
      "type": "string",
      "description": "The commit the wave started from."
    },
    "stories": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": {
            "type": "string"
          },
          "position": {
            "type": "string",
            "enum": [
              "ready",
              "red",
              "green",
              "reviewed",
              "evidenced",
              "delivered"
            ],
            "description": "See topic:story-life."
          },
          "worktree": {
            "type": "string",
            "description": "Absolute path of the story's worktree."
          },
          "tree": {
            "type": "string",
            "description": "The root that finding paths are relative to."
          },
          "branch": {
            "type": "string"
          },
          "base": {
            "type": "string",
            "description": "The recorded commit the branch was cut from (topic:worktrees)."
          },
          "head": {
            "type": "string"
          },
          "story_path": {
            "type": "string"
          },
          "bcs": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Contract ids."
          },
          "bc_paths": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "The absolute project path of each id in bcs, in the same order; the empty string in the position of an id that derives to no project file (S5P-N11: a reviewer has no shell to resolve an id)."
          },
          "acs": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Acceptance criteria."
          },
          "conventions": {
            "type": "string",
            "description": "Absolute path of the project's conventions.md; empty when the project has none."
          },
          "demo_dir": {
            "type": "string",
            "description": "Absolute path of the story's demo evidence directory (.factory/demo/<cycle>/<story>); created by the demo step, not by the survey."
          },
          "criticality": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "kind": {
            "type": "string",
            "enum": [
              "feature",
              "fix",
              "port",
              "facade",
              "docs",
              "chore",
              "harness"
            ]
          },
          "tests_agent": {
            "type": "string",
            "description": "The agent of the story's tests stage, from its kind; empty when the kind has no tests stage."
          },
          "tests_method": {
            "type": "string",
            "description": "The story's resolved tests-stage method; empty when the kind has no tests stage."
          },
          "impl_agent": {
            "type": "string",
            "description": "The agent of the story's implement stage, from its kind."
          },
          "impl_method": {
            "type": "string",
            "description": "The story's resolved implement-stage method; empty when it has none."
          },
          "red_gate": {
            "type": "boolean",
            "description": "Whether the story's kind has a red gate (the story-kind row), so the gates expect a passing red record."
          },
          "repo": {
            "type": "string"
          },
          "security": {
            "type": "boolean"
          },
          "ui": {
            "type": "boolean"
          },
          "demo_required": {
            "type": "boolean"
          },
          "waived": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "guidance": {
            "type": "string"
          },
          "descope_notes": {
            "type": "array",
            "items": {
              "type": "string",
              "maxLength": 200
            },
            "description": "The one-line notices the unit carries for dependencies of its cycle a person descoped; empty where the story stands on no descoped dependency."
          },
          "deferred": {
            "type": "array",
            "items": {
              "type": "object"
            }
          },
          "diff_patch": {
            "type": "string",
            "description": "Path of the latest diff patch; empty before the first green gate."
          },
          "test_output": {
            "type": "string"
          },
          "review_rules": {
            "type": "string",
            "description": "Path of review-rules.md; empty when the project has none."
          },
          "dirty": {
            "type": "boolean"
          },
          "open_pr": {
            "type": "string"
          },
          "rounds_used": {
            "type": "integer",
            "minimum": 0
          },
          "blocked": {
            "type": "object",
            "properties": {
              "kind": {
                "type": "string"
              },
              "decision": {
                "type": "string"
              },
              "open": {
                "type": "boolean"
              }
            }
          },
          "fixes": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "For a fix story: the keys of the findings it answers."
          },
          "review_items": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Items beyond the acceptance criteria that a review accounts for; only `checked` counts (F-ITEMS). Empty while flags are not on."
          }
        },
        "required": [
          "id",
          "position",
          "worktree",
          "tree",
          "branch",
          "base",
          "head",
          "story_path",
          "bcs",
          "bc_paths",
          "acs",
          "conventions",
          "demo_dir",
          "criticality",
          "kind",
          "tests_agent",
          "tests_method",
          "impl_agent",
          "impl_method",
          "red_gate",
          "repo",
          "security",
          "ui",
          "demo_required",
          "waived",
          "guidance",
          "descope_notes",
          "deferred",
          "diff_patch",
          "test_output",
          "review_rules",
          "dirty",
          "open_pr",
          "rounds_used",
          "blocked",
          "fixes",
          "review_items"
        ]
      }
    },
    "needs": {
      "type": "object",
      "properties": {
        "security": {
          "type": "boolean"
        },
        "ui": {
          "type": "boolean"
        }
      },
      "required": [
        "security",
        "ui"
      ],
      "description": "The capability flags any story in the wave set."
    },
    "holdout_batches": {
      "type": "array",
      "items": {
        "type": "array",
        "items": {
          "type": "string"
        },
        "description": "The scenario ids of one holdout batch; the script joins each batch with ids.join(', ')."
      },
      "description": "The holdout scenarios grouped into batches; each inner list is joined into one scenario list."
    },
    "fix_units": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": {
            "type": "string"
          },
          "position": {
            "type": "string",
            "enum": [
              "ready",
              "red",
              "green",
              "reviewed",
              "evidenced",
              "delivered"
            ],
            "description": "See topic:story-life."
          },
          "worktree": {
            "type": "string",
            "description": "Absolute path of the story's worktree."
          },
          "tree": {
            "type": "string",
            "description": "The root that finding paths are relative to."
          },
          "branch": {
            "type": "string"
          },
          "base": {
            "type": "string",
            "description": "The recorded commit the branch was cut from (topic:worktrees)."
          },
          "head": {
            "type": "string"
          },
          "story_path": {
            "type": "string"
          },
          "bcs": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Contract ids."
          },
          "bc_paths": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "The absolute project path of each id in bcs, in the same order; the empty string in the position of an id that derives to no project file (S5P-N11: a reviewer has no shell to resolve an id)."
          },
          "acs": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Acceptance criteria."
          },
          "conventions": {
            "type": "string",
            "description": "Absolute path of the project's conventions.md; empty when the project has none."
          },
          "demo_dir": {
            "type": "string",
            "description": "Absolute path of the story's demo evidence directory (.factory/demo/<cycle>/<story>); created by the demo step, not by the survey."
          },
          "criticality": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "kind": {
            "type": "string",
            "enum": [
              "feature",
              "fix",
              "port",
              "facade",
              "docs",
              "chore",
              "harness"
            ]
          },
          "tests_agent": {
            "type": "string",
            "description": "The agent of the story's tests stage, from its kind; empty when the kind has no tests stage."
          },
          "tests_method": {
            "type": "string",
            "description": "The story's resolved tests-stage method; empty when the kind has no tests stage."
          },
          "impl_agent": {
            "type": "string",
            "description": "The agent of the story's implement stage, from its kind."
          },
          "impl_method": {
            "type": "string",
            "description": "The story's resolved implement-stage method; empty when it has none."
          },
          "red_gate": {
            "type": "boolean",
            "description": "Whether the story's kind has a red gate (the story-kind row), so the gates expect a passing red record."
          },
          "repo": {
            "type": "string"
          },
          "security": {
            "type": "boolean"
          },
          "ui": {
            "type": "boolean"
          },
          "demo_required": {
            "type": "boolean"
          },
          "waived": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "guidance": {
            "type": "string"
          },
          "descope_notes": {
            "type": "array",
            "items": {
              "type": "string",
              "maxLength": 200
            },
            "description": "The one-line notices the unit carries for dependencies of its cycle a person descoped; empty where the story stands on no descoped dependency."
          },
          "deferred": {
            "type": "array",
            "items": {
              "type": "object"
            }
          },
          "diff_patch": {
            "type": "string",
            "description": "Path of the latest diff patch; empty before the first green gate."
          },
          "test_output": {
            "type": "string"
          },
          "review_rules": {
            "type": "string",
            "description": "Path of review-rules.md; empty when the project has none."
          },
          "dirty": {
            "type": "boolean"
          },
          "open_pr": {
            "type": "string"
          },
          "rounds_used": {
            "type": "integer",
            "minimum": 0
          },
          "blocked": {
            "type": "object",
            "properties": {
              "kind": {
                "type": "string"
              },
              "decision": {
                "type": "string"
              },
              "open": {
                "type": "boolean"
              }
            }
          },
          "fixes": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "For a fix story: the keys of the findings it answers."
          },
          "review_items": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Items beyond the acceptance criteria that a review accounts for; only `checked` counts (F-ITEMS). Empty while flags are not on."
          }
        },
        "required": [
          "id",
          "position",
          "worktree",
          "tree",
          "branch",
          "base",
          "head",
          "story_path",
          "bcs",
          "bc_paths",
          "acs",
          "conventions",
          "demo_dir",
          "criticality",
          "kind",
          "tests_agent",
          "tests_method",
          "impl_agent",
          "impl_method",
          "red_gate",
          "repo",
          "security",
          "ui",
          "demo_required",
          "waived",
          "guidance",
          "descope_notes",
          "deferred",
          "diff_patch",
          "test_output",
          "review_rules",
          "dirty",
          "open_pr",
          "rounds_used",
          "blocked",
          "fixes",
          "review_items"
        ]
      },
      "description": "Admitted story units, given when the measured gate failed: the fix stories to start."
    },
    "holdout": {
      "type": "object",
      "description": "What holdoutFindings() needs besides the scores (topic:holdout-findings).",
      "properties": {
        "seed": {
          "type": "string",
          "description": "The rotation seed."
        },
        "contracts": {
          "type": "object",
          "description": "Scenario id to the contract ids it cites.",
          "additionalProperties": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        }
      }
    },
    "test_output": {
      "type": "string",
      "description": "Green gate: path of the log holding every configured command's output (green.<sha12>.log). Empty when the gate wrote none."
    },
    "changed_files": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Green gate with --since: the files the range changed (vsdd.state.verdicts.changed_files, --no-renames); [] without --since."
    }
  },
  "required": [
    "ok",
    "diff_patch",
    "gate",
    "subject",
    "passed",
    "sha",
    "evidence",
    "metrics",
    "failures",
    "flaky",
    "findings",
    "unit",
    "error",
    "pending",
    "worktree",
    "base",
    "stories",
    "needs",
    "holdout_batches",
    "fix_units",
    "holdout",
    "test_output",
    "changed_files"
  ]
};
const S_DELTA_DATA = {
  "type": "object",
  "properties": {
    "intent": {
      "type": "string",
      "enum": [
        "feature",
        "enhancement",
        "bug-fix",
        "deprecation",
        "port"
      ],
      "description": "The change the delta makes: feature, enhancement, bug-fix, deprecation or port."
    },
    "severity": {
      "type": "string",
      "enum": [
        "",
        "critical",
        "high",
        "medium",
        "low"
      ],
      "description": "Of a bug fix; empty for any other intent."
    },
    "contracts_changed": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "The contract ids the delta changes."
    },
    "contracts_added": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "The contract ids the delta adds."
    },
    "modules": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "The module names the delta touches."
    },
    "critical_modules": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Those of modules that are critical; empty when none."
    },
    "cross_repo": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "The repositories touched."
    },
    "ui": {
      "type": "boolean",
      "description": "Whether the change has a user-visible surface."
    },
    "files_estimate": {
      "type": "integer",
      "minimum": 0,
      "description": "The estimated count of files the change touches."
    }
  },
  "required": [
    "intent",
    "severity",
    "contracts_changed",
    "contracts_added",
    "modules",
    "critical_modules",
    "cross_repo",
    "ui",
    "files_estimate"
  ]
};
const S_OUTLINE_DATA = {
  "type": "object",
  "properties": {
    "epics": {
      "type": "array",
      "description": "The epics of the plan.",
      "items": {
        "type": "object",
        "description": "One epic and the stories that realise it.",
        "properties": {
          "id": {
            "type": "string",
            "description": "The epic id."
          },
          "title": {
            "type": "string",
            "description": "The epic's title."
          },
          "contracts": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "The contract ids the epic realises."
          },
          "stories": {
            "type": "array",
            "description": "The epic's stories.",
            "items": {
              "type": "object",
              "description": "One story of the epic.",
              "properties": {
                "id": {
                  "type": "string",
                  "description": "The story id."
                },
                "title": {
                  "type": "string",
                  "description": "The story's title."
                },
                "depends_on": {
                  "type": "array",
                  "items": {
                    "type": "string"
                  },
                  "description": "The story ids this story depends on."
                }
              },
              "required": [
                "id",
                "title",
                "depends_on"
              ]
            }
          }
        },
        "required": [
          "id",
          "title",
          "contracts",
          "stories"
        ]
      }
    }
  },
  "required": [
    "epics"
  ]
};
const S_MODULE_MAP_DATA = {
  "type": "object",
  "properties": {
    "modules": {
      "type": "array",
      "description": "The modules of the codebase.",
      "items": {
        "type": "object",
        "description": "One module of the map.",
        "properties": {
          "name": {
            "type": "string",
            "description": "The module's name."
          },
          "language": {
            "type": "string",
            "description": "The module's implementation language."
          },
          "paths": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "The path globs the module covers."
          },
          "files": {
            "type": "integer",
            "minimum": 0,
            "description": "The number of source files in the module."
          }
        },
        "required": [
          "name",
          "language",
          "paths",
          "files"
        ]
      }
    }
  },
  "required": [
    "modules"
  ]
};
const S_SCORE_DATA = {
  "type": "object",
  "properties": {
    "scores": {
      "type": "array",
      "description": "The scores the scorers gave.",
      "items": {
        "type": "object",
        "description": "One scorer's score of one idea.",
        "properties": {
          "idea": {
            "type": "string",
            "description": "The idea scored."
          },
          "dimension": {
            "type": "string",
            "description": "The scoring dimension."
          },
          "evidence": {
            "type": "string",
            "description": "What the score rests on."
          },
          "value": {
            "type": "number",
            "minimum": 1,
            "maximum": 10,
            "description": "From 1 to 10."
          }
        },
        "required": [
          "idea",
          "dimension",
          "evidence",
          "value"
        ]
      }
    }
  },
  "required": [
    "scores"
  ]
};
const S_SWEEP_DATA = {
  "type": "object",
  "properties": {
    "sweep": {
      "type": "string",
      "description": "The sweep's name."
    },
    "findings": {
      "type": "array",
      "description": "The findings the sweep made.",
      "items": {
        "type": "object",
        "properties": {
          "key": {
            "type": "string",
            "maxLength": 200,
            "description": "Stable identity, <category>:<path>:<symbol or clause>. The same defect has the same key in every pass."
          },
          "title": {
            "type": "string",
            "maxLength": 160
          },
          "severity": {
            "type": "string",
            "enum": [
              "critical",
              "high",
              "medium",
              "low"
            ]
          },
          "category": {
            "type": "string",
            "enum": [
              "spec-fidelity",
              "test",
              "code",
              "security",
              "integration",
              "performance",
              "accessibility",
              "ux",
              "docs",
              "spec",
              "traceability",
              "holdout",
              "formal",
              "coverage"
            ]
          },
          "scope": {
            "type": "string",
            "enum": [
              "unit",
              "integration",
              "system",
              "spec"
            ]
          },
          "owner": {
            "type": "string",
            "enum": [
              "product-owner",
              "architect",
              "ux-designer",
              "story-writer",
              "test-writer",
              "implementer",
              "verifier",
              "technical-writer",
              "devops",
              "codebase-analyzer",
              "demo-recorder"
            ],
            "description": "The roster agent that should fix it. Fixes are routed on this field."
          },
          "location": {
            "type": "object",
            "properties": {
              "path": {
                "type": "string",
                "description": "Relative to the root of the reviewed tree: the unit's worktree for a story, the integration worktree for a wave or a release, the project root for files under .factory/."
              },
              "line_start": {
                "type": "integer"
              },
              "line_end": {
                "type": "integer"
              },
              "quote": {
                "type": "string",
                "maxLength": 400
              }
            },
            "required": [
              "path"
            ]
          },
          "spec_ref": {
            "type": "string",
            "description": "Contract clause or acceptance criterion violated; empty if none."
          },
          "repro": {
            "type": "string",
            "maxLength": 800,
            "description": "Command or scenario that shows the defect; empty if none."
          },
          "observed": {
            "type": "string",
            "maxLength": 600
          },
          "expected": {
            "type": "string",
            "maxLength": 600
          },
          "suggestion": {
            "type": "string",
            "maxLength": 600
          },
          "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          }
        },
        "required": [
          "key",
          "title",
          "severity",
          "category",
          "scope",
          "owner",
          "location",
          "spec_ref",
          "repro",
          "observed",
          "expected"
        ]
      }
    },
    "fixable": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "description": "Keys of the findings that can be fixed mechanically."
    }
  },
  "required": [
    "sweep",
    "findings",
    "fixable"
  ]
};
const S_RELEASE = {
  "type": "object",
  "properties": {
    "ok": {
      "type": "boolean",
      "description": "Whether the run did the next missing part of the release; false with error set."
    },
    "error": {
      "type": "string",
      "description": "One line; empty when ok."
    },
    "state": {
      "type": "string",
      "description": "The part of the release the command reached; empty when it could not run."
    },
    "version": {
      "type": "string",
      "description": "The version the release prepares or published; empty when the command could not run."
    },
    "tag": {
      "type": "string",
      "description": "The release tag; empty until the publish part makes it."
    }
  },
  "required": [
    "ok",
    "error",
    "state",
    "version",
    "tag"
  ]
};
const S_REPOS_SPLIT = {
  "type": "object",
  "properties": {
    "ok": {
      "type": "boolean",
      "description": "Whether the member repositories were split; false with error set."
    },
    "error": {
      "type": "string",
      "description": "One line; empty when ok."
    },
    "repos": {
      "type": "array",
      "description": "The member repositories.",
      "items": {
        "type": "object",
        "description": "One [[repo]] entry: the keys every entry carries.",
        "properties": {
          "name": {
            "type": "string",
            "description": "The repository's name."
          },
          "path": {
            "type": "string",
            "description": "The repository's path."
          }
        },
        "required": [
          "name",
          "path"
        ]
      }
    }
  },
  "required": [
    "ok",
    "error",
    "repos"
  ]
};
// <<< generated:schemas
const RUN = {
  id: '', dir: '', root: '', wf: '', tier: null, agents: 0, spikes: 0,
  limits: { agents: 900, story_agents: 40, stories_per_run: 24, attempts: 2, passes: 3, rounds: 3, delivery_rounds: 3, gate_minutes: 60, ci_minutes: 30, spikes_per_step: 2, spikes_per_run: 6, spike_minutes: 20 },
}
const TOKEN_FLOOR = 20000 // the smallest token budget a step may start with
// The survey returns limits under these names (blueprint 4.12); an unknown key fails the run.
const LIMIT_KEYS = ['agents', 'story_agents', 'stories_per_run', 'attempts', 'passes', 'rounds', 'delivery_rounds', 'gate_minutes', 'ci_minutes', 'spikes_per_step', 'spikes_per_run', 'spike_minutes']
function applyLimits(from) {
  for (const k of Object.keys(from || {})) {
    if (!LIMIT_KEYS.includes(k)) throw new Error(`Unknown limit key "${k}" from the survey.`)
    RUN.limits[k] = from[k]
  }
}
const safe = (s) => (/^[A-Za-z0-9][A-Za-z0-9._\/-]*$/.test(String(s || '')) ? String(s) : '') // identifiers only; never an option (-C...)
const shellWord = (w) => { const s = String(w); return /^[A-Za-z0-9._\/-]*$/.test(s) ? s : "'" + s.replace(/'/g, "'\\''") + "'" } // one POSIX shell word: quoted (each ' as '\'') unless every character is in safe()'s set
const enc = (s) => encodeURIComponent(String(s || '')).replace(/[!'()*]/g, (c) => '%' + c.charCodeAt(0).toString(16).toUpperCase()) // free text on a command line; even the RFC 3986 extras; the tool decodes it
// A person's typed text, or an object, becomes the argument object; a key=value word is a named argument only when key is in names. `guidance=` is the one name whose value is prose (ORCH-636): its value runs to the next `<name>=` of names or to the line's end.
function parseArgs(raw, main, names = []) {
  if (raw && typeof raw === 'object') return raw
  const out = {}, rest = [], prose = names.includes('guidance')
  let hold = false
  for (const w of String(raw || '').trim().split(/\s+/).filter(Boolean)) {
    const m = /^([a-z_-]+)=(.+)$/.exec(w)
    if (prose && m && m[1] === 'guidance') { out.guidance = out.guidance ? out.guidance + ' ' + m[2] : m[2]; hold = true }
    else if (m && names.includes(m[1])) { out[m[1]] = m[2]; hold = false }
    else if (prose && hold) out.guidance = `${out.guidance} ${w}`
    else rest.push(w)
  }
  if (rest.length) out[main] = rest.join(' ')
  return out
}
const stepSchema = (data) => ({
  type: 'object',
  properties: { ...S_STEP_RESULT.properties, spike_request: S_SPIKE_REQUEST, data: data || { type: 'object', properties: {} } },
  required: S_STEP_RESULT.required,
})
const made = (id, status, kind, reason) => ({ step: { ...id, attempt: 0 }, status, summary: reason, head: '', blocked: { kind, reason }, data: {} })
// What every step is told. o.closing is a vsdd command without "vsdd"; with o.each the command holds <id> and is run once per item, and gated() requires every entry to pass.
function brief(id, n, task, spikes, o) {
  return [
    `Method: ${o.method}. Read ${RUN.root}/methods/${o.method}.md first.`,
    task,
    `Project directory: ${RUN.dir}.`,
    'You are running as a workflow step. If you cannot finish without an experiment, stop, return status "needs_spike" and fill spike_request with one question. A spike will be run for you in isolation and this step will be started again with the finding.',
    spikes.length ? `Spike findings already obtained for this step: ${JSON.stringify(spikes)}` : '',
    n > 1 || o.dirty ? 'Earlier work on this step may be on disk, some of it uncommitted. Check before redoing it.' : '',
    `Return step = ${JSON.stringify({ ...id, attempt: n })} unchanged. The store holds the result to these limits: the summary is at most ${S_STEP_RESULT.properties.summary.maxLength} characters, data is present (an empty object where the method names none), and every gate entry is the gate's output whole.`,
    o.closing
      ? `Finish by running${o.each ? `, once for each ${o.each}` : ''}: vsdd -C ${shellWord(RUN.dir)} ${o.closing} --wait 540 --json  with a Bash timeout of 600000. If it prints state "pending", run the same command again. Put its final output in gates.`
      : '',
  ].filter(Boolean).join('\n')
}
// One research spike. Nothing about the asker is on the command line: vsdd spike open reads it from the needs_spike step record, stepKey; the label and the named form are prelude-run-spike.md's (RW P2).
async function runSpike(req, stepKey, phaseTitle, named) {
  const mode = named ? named.mode : 'open'
  if (named && mode !== 'open' && mode !== 'close') throw new Error('runSpike() mode is open or close.')
  if (named && !safe(named.name)) throw new Error('runSpike() was given no usable spike name.')
  RUN.spikes++
  RUN.agents++
  const tier = RUN.tier || TIER[ROLE['spike-runner']] // the spike runner's own tier, for every kind of spike
  const cmd = `vsdd -C ${shellWord(RUN.dir)} spike`
  const ref = safe(req.ref) ? ` --ref ${safe(req.ref)}` : '', name = named ? safe(named.name) : ''
  let prompt, label
  if (named) {
    prompt = [
      `Method: spike. Read ${RUN.root}/methods/spike.md first.`,
      mode === 'open' ? `Named spike ${name}. Mission, or what to do in this session: ${req.question}` : `Close the named spike ${name}.`,
      `First run: ${cmd} open --name ${name} --run ${RUN.id}${ref} --json`,
      'If it refuses, return its finding (verdict "refused") and do nothing else.',
      mode === 'open'
        ? `Make one bounded increment in the worktree the reply names, keep its .spike/STATE.md and .spike/TASKS.md current, and write the ledger's state as answer and the next action as follow_up into a JSON file in the temporary directory, then run: ${cmd} record --id <ledger_id> --json-file <that file> --increment`
        : `If its state is "opened", no spike of that name was open and this call opened an empty one: close it with the command below and a "refused" finding whose answer is "no named spike ${name} was open; this call's empty one is closed". Otherwise take the final finding from the reply's entry and its worktree's two ledger files, then run: ${cmd} close --name ${name} --json-file <that file>`,
    ].join('\n')
    label = `spike ${mode} ${name}`
  } else {
    prompt =
      `Method: spike. Read ${RUN.root}/methods/spike.md first.\n` +
      `Question: ${req.question}\nWhy it blocks: ${req.why_blocking}\n` +
      `Suggested method: ${req.method_hint || 'your choice'}\nDone when: ${req.done_when || 'the question has an answer with evidence'}\n` +
      `First run: ${cmd} open --run ${RUN.id}${stepKey ? ` --step ${stepKey}` : ''} --ref ${safe(req.ref) || 'integration'} --json\n` +
      'If it returns an existing finding, return that finding with cached = true and do nothing else. If it refuses, return ' +
      'a finding with verdict "refused" and its reason. Otherwise run the experiment inside your own worktree only. Write the ' +
      `finding as JSON to a file in the temporary directory, then run: ${cmd} record --id <ledger_id> --json-file <that file>  and return the same finding.`
    // The label carries the run id (WR-prelude-11) for the spike-bounds rule's round to parse back.
    label = `spike ${RUN.spikes} ${RUN.id}: ${stepKey ? stepKey : String(req.question || '').slice(0, 48)}`
  }
  const f = await agent(prompt, {
    agentType: 'vsdd-factory:spike-runner', model: tier.model, effort: tier.effort,
    schema: named && mode === 'open' ? { ...S_SPIKE_FINDING, required: ['answer'] } : S_SPIKE_FINDING,
    phase: phaseTitle, label,
    isolation: 'worktree', // always, research included: a step does not inherit the agent file's isolation
  })
  return f || (named ? null : { ledger_id: '', question: req.question, verdict: 'inconclusive', answer: 'The spike agent returned nothing.', method: '', evidence: [], confidence: 0, cached: false })
}
// Run one step. o.method is required; retries an unusable result; serves spike requests within the limits. The identity carries the method and, on review, fix and arbitrate steps, the loop and pass (topics/verdicts.md), so a re-run of one pass writes new records instead of overwriting old ones.
async function step(type, name, subject, task, o = {}) {
  if (!o.method) throw new Error(`Step ${name} names no method.`)
  const tier = RUN.tier || TIER[OVERRIDE[`${RUN.wf}/${o.stage || name}`] || ROLE[type]]
  if (!tier) throw new Error(`Agent "${type}" is not in the roster, and no tier override covers ${RUN.wf}/${o.stage || name}.`)
  const id = { run: RUN.id, workflow: RUN.wf, name, subject, method: o.method, ...(o.pass ? { loop: o.loop || 1, pass: o.pass } : {}) }
  const spikes = o.spikes || []
  let bad = 0, refused = ''
  for (let n = 1; ; n++) {
    if (RUN.agents >= RUN.limits.agents)
      return made(id, 'blocked', 'agent_budget', 'The agent budget for this run is spent.')
    if (typeof budget !== 'undefined' && budget.total && budget.remaining() < TOKEN_FLOOR)
      return made(id, 'blocked', 'agent_budget', 'The token budget for this run is nearly spent.')
    RUN.agents++
    // ORCH-1552: the step's next attempt starts with the last refusal's sentence in its task, its full stop repaired.
    // The identity's attempt is brief's own stamp (the base's Return-step line carried it first).
    const said = refused ? `${refused}.` : refused
    const retryTask = said ? `${task}\nThe step's last attempt was refused: ${said} Start the step again; the store holds every result to its limits.` : task
    const r = await agent(brief(id, n, retryTask, spikes, o), {
      agentType: 'vsdd-factory:' + type, model: tier.model, effort: tier.effort, schema: stepSchema(o.data),
      phase: o.phase, label: `${subject} · ${name} #${n}`,
    })
    if (!r || !r.step || r.step.name !== name || r.step.subject !== subject || r.step.method !== o.method || (o.pass && (r.step.loop !== (o.loop || 1) || r.step.pass !== o.pass))) { // ORCH-33: a review, fix or arbitrate result names the loop and pass its brief gave it
      // A result that names another step is never taken and its error key is never read: the
      // refusal is one of two fixed sentences (prelude.test.mjs p15; ORCH-1851).
      refused = !r ? 'the agent ended without a recorded result'
        : 'the result the agent returned does not name this step'
      if (++bad >= RUN.limits.attempts)
        return { ...made(id, 'failed', 'other', 'The step returned no usable result.'), step: { ...id, attempt: n }, refused }
      continue
    }
    refused = '' // a usable result answers the refusal: the attempt after a spike is not told of it again
    if (r.status !== 'needs_spike') return r
    const q = r.spike_request
    if (!q || !q.question) return made(id, 'failed', 'other', 'The step asked for a spike without a question.')
    const over = spikes.length >= RUN.limits.spikes_per_step || RUN.spikes >= RUN.limits.spikes_per_run
    if (over) return { ...r, status: 'blocked', blocked: { kind: 'spike_limit', reason: 'The spike limit for this step or run is reached.', question: q.question } }
    // The tool also counts per run id: parent and children share the limit.
    const f = await runSpike({ ...q, ref: q.ref || r.head || '' }, `${RUN.wf}/${subject}/${name}.${n}`, o.phase)
    if (f.verdict === 'refused') return { ...r, status: 'blocked', blocked: { kind: 'spike_limit', reason: f.answer, question: q.question } }
    spikes.push(f)
  }
}
// Run a step until its gate passes on the commit it left behind; spike findings carry across attempts. With o.each (CL-R3; E1 to E4 in topics/prelude-steps.md): the last entry of a subject counts, its sha is not held to head, subjects already answered are answered again, needs are empty.
async function gated(type, name, subject, task, gate, o = {}) {
  let note = '', seen = new Set()
  const spikes = []
  for (let i = 1; i <= RUN.limits.attempts; i++) {
    // Keep o.stage for every attempt, so the OVERRIDE lookup resolves the retry's tier.
    const r = await step(type, i === 1 ? name : `${name}-retry${i - 1}`, subject, task + note, { ...o, stage: o.stage || name, spikes })
    if (r.status !== 'done') return r
    const all = (r.gates || []).filter((x) => x.gate === gate)
    const units = (r.data && r.data.units) || []
    let gs = [all.filter((g) => g.sha === r.head).pop() || all[all.length - 1]].filter(Boolean), ok = (g) => g.passed && g.sha === r.head, bad = gs.filter((g) => !ok(g)), why = [] // ORCH-708: without o.each the answer at the step's own head counts (the last entry whose sha is r.head, else the last), not the first
    if (o.each) { // E1 the last entry of a subject; E2 a story's sha is gate plan's, not this step's head
      const last = new Map(); for (const g of all) last.set(g.subject, g)
      gs = [...last.values()]; ok = (g) => g.passed && units.some((u) => u.id === g.subject)
      for (const s of seen) if (!last.has(s)) why.push(`${s}: no gate result this time`) // E3
      for (const g of gs) seen.add(g.subject)
      for (const g of (bad = gs.filter((g) => !ok(g)))) why.push(`${g.subject}: ` + (g.passed ? 'passed, but its unit is not in data.units' : (g.failures || []).join('; ')))
      const keyOf = (n) => (typeof n === 'string' ? n : JSON.stringify(n))
      // E4 over every entry of this attempt (prelude-steps.md), not the last entry of each subject
      const lists = all.filter((g) => Array.isArray(g.metrics && g.metrics.missing)).map((g) => g.metrics.missing.map(keyOf))
      const needs = lists.length ? lists.reduce((a, s) => a.filter((n) => s.includes(n))) : null // E4
      if (gs.length && (needs === null || needs.length)) why.push(`the route still needs: ${needs === null ? 'unknown (no result listed metrics.missing)' : needs.join(', ')}`)
    }
    if (gs.length && !bad.length && !why.length) return r
    const failures = o.each ? why : bad.map((g) => (g.failures || []).join('; '))
    note = `\nThe ${gate} gate did not pass last time: ${gs.length || failures.length ? failures.join(' | ').slice(0, 1500) : 'no gate result was returned'}. Deal with that first.` +
      (o.each ? ` Then run the closing command again for every ${o.each}, and return every unit.` : '')
  }
  return made({ run: RUN.id, workflow: RUN.wf, name, subject, method: o.method }, 'blocked', 'gate', `The ${gate} gate still fails after ${RUN.limits.attempts} attempts.`)
}
function emptyOf(schema) {
  const s = (schema && schema.anyOf && schema.anyOf[0]) || schema || {}, out = {}
  for (const key of s.required || []) {
    const p = (s.properties || {})[key] || {}
    const t = p.type
    out[key] = (Array.isArray(p.oneOf) && p.oneOf.some((b) => b && b.type === 'null')) ? null : t === 'integer' || t === 'number' ? 0 : t === 'boolean' ? false : t === 'array' ? [] : t === 'object' ? emptyOf(p) : ''
  }
  return out
}
// The vsdd commands whose call survives being moved to the background (topics/long-commands.md); the relay names a job to the clerk by its own list, so no script can forget (D4).
const JOB_COMMANDS = ['gate red', 'gate green', 'gate wave', 'gate release', 'gate ingest', 'gate contracts', 'gate integration', 'gate sweep', 'story deliver', 'release', 'plan schedule', 'sync']
// The first required key the answer lost, dotted at every depth the schema names ('config.frame'); '' when none is. A required value of the wrong type is the key lost; a null branch keeps its null (ORCH-205).
function lostKey(schema, answer, prefix) {
  const s = (schema && schema.anyOf && schema.anyOf[0]) || schema || {}
  for (const key of s.required || []) {
    const node = (s.properties || {})[key] || {}, path = prefix ? `${prefix}.${key}` : key
    const have = answer ? answer[key] : undefined, kind = node.type
    const nullOk = Array.isArray(node.oneOf) && node.oneOf.some((b) => b && b.type === 'null'), shaped = kind === 'object' ? typeof have === 'object' && !Array.isArray(have) : kind === 'array' ? Array.isArray(have) : kind === 'string' ? typeof have === 'string' : kind === 'boolean' ? typeof have === 'boolean' : kind === 'integer' || kind === 'number' ? typeof have === 'number' : undefined
    if (have === undefined || (have === null && !nullOk) || shaped === false) return path
    if (kind === 'object') { const sub = lostKey(node, have, path); if (sub) return sub }
  }
  return ''
}
// Run one vsdd command through the clerk and return its JSON output. One retry on nothing or on a lost key.
async function relay(name, subject, command, schema, phaseTitle) {
  const full = RUN.dir ? command.replace(/^vsdd /, `vsdd -C ${shellWord(RUN.dir)} `) : command
  const rest = command.startsWith('vsdd ') ? command.slice(5) : null // the command without its "vsdd" head
  const job = rest && JOB_COMMANDS.some((j) => rest === j || rest.startsWith(j + ' ')) ? ' This command is a job.' : ''
  let lost = ''
  for (let n = 1; n <= 2; n++) {
    // No agent-limit check: the checkpoint releases the lock and must always
    // be attempted; runStories reserves the close (the child deliver relay too).
    RUN.agents++
    const r = await agent(
      'Run exactly this command, with a Bash timeout of 600000, and return the JSON it prints as your result, whole: every key of every object the schema names. ' +
        'If the JSON has state "pending", run the same command again, and repeat until it does not. Do not interpret, repair or summarise it. If a call that finished printed no JSON, return ' + JSON.stringify(emptyOf(schema)) + ' with "error" set to what it printed. ' +
        'Call `vsdd` by its bare name; when a call ends 127 (the program was not found), do not search for it and do not call it by another path: return the schema\'s empty object with "ok" false and "error" set to "vsdd_not_on_path". ' +
        'If the call is moved to the background and your task says the command is a job, run the same command again: it re-attaches. Otherwise wait for it, as the notice says.' + job + '\n' + full,
      {
        agentType: 'vsdd-factory:clerk', model: (RUN.tier || TIER.clerk).model, effort: (RUN.tier || TIER.clerk).effort,
        schema, phase: phaseTitle, label: `${subject} · ${name}${n > 1 ? ' (retry)' : ''}`,
      },
    )
    if (r && !(lost = lostKey(schema, r, ''))) return r
  }
  if (lost) return { ...emptyOf(schema), ok: false, error: `The clerk's relay lost ${lost}.` }
  return { ...emptyOf(schema), ok: false, error: 'The clerk step returned nothing, twice.' }
}
// Start child stories (wave, verify, feature, maintain, multi). A batch starts only if it fits beside the close reserve; a child that throws or returns nothing is charged its full budget. A child's spike share is 0 when the run's spikes_per_run is 0; a child is charged r.counts, else r.agents.
async function runStories(units, extra = {}) {
  const per = RUN.limits.story_agents
  const fit = Math.max(0, Math.floor((RUN.limits.agents - RUN.agents - CLOSE_RESERVE) / per))
  const batch = units.slice(0, Math.min(fit, RUN.limits.stories_per_run))
  const share = RUN.limits.spikes_per_run ? Math.max(1, Math.floor((RUN.limits.spikes_per_run - RUN.spikes) / Math.max(1, batch.length))) : 0
  const lost = (u, why) => ({ subject: u.id, status: 'failed', summary: why, deferred: [], agents: per, spikes: 0 })
  const rs = await parallel(batch.map((u) => async () => {
    try {
      return await workflow('vsdd-factory:story', {
        ...extra, story: u.id, position: u, run_id: RUN.id, project_dir: RUN.dir, plugin_root: RUN.root, tier: RUN.tier,
        limits: { ...RUN.limits, agents: per, spikes_per_run: share },
      })
    } catch (e) {
      return lost(u, String(e).slice(0, 300))
    }
  }))
  const results = rs.map((r, i) => r || lost(batch[i], 'The story run returned nothing.'))
  results.forEach((r) => { RUN.agents += (r.counts && r.counts.agents) ?? r.agents ?? per; RUN.spikes += (r.counts && r.counts.spikes) ?? r.spikes ?? 0 })
  return { results, skipped: units.slice(batch.length) }
}
const HARD = ['critical', 'high']
// True for a finding a caller denied `holdout` may not see (topics/walled-findings.md): the category, or a location under a `.factory/holdout/` tree, the path read as text — backslashes are slashes, `..` collapses, absolute paths too. Never throws.
function walled(f) {
  if (!f || typeof f !== 'object') return false
  if (f.category === 'holdout') return true
  const segs = []
  for (const seg of String((f.location || {}).path || '').split('\\').join('/').split('/')) {
    if (seg === '..' && segs.length && segs[segs.length - 1] !== '..') segs.pop()
    else if (seg && seg !== '.') segs.push(seg)
  }
  let p = segs.join('/'), at = p.lastIndexOf('/.factory/')
  if (at >= 0) p = p.slice(at + '/.factory/'.length)
  else if (p.startsWith('.factory/')) p = p.slice('.factory/'.length)
  return p === 'holdout' || p.startsWith('holdout/')
}
// ORCH-765: on a partial or blocked end the summary names the next step the result's next holds; topics/result-schemas.md owns the forms.
function withStoppedWords(status, summary, next) {
  if (status !== 'partial' && status !== 'blocked') return summary
  const tail = '; read no record of the run.', again = ' Read no record of the run.', s = String(summary || '').trim()
  const cmd = next && next.kind === 'workflow' && /^[a-z][a-z-]*$/.test(String(next.command || '')) ? String(next.command) : ''
  const hasArgs = next && next.args && typeof next.args === 'object' && !Array.isArray(next.args) && Object.keys(next.args).length > 0
  let words = ''
  if (cmd) {
    // a next that carries args is named by the driver, never by its arguments: the drive skill hands next.args to the workflow whole
    words = hasArgs
      ? `The run stopped before its end: run /vsdd-factory:drive${tail}`
      : `The run stopped before its end: run /vsdd-factory:${cmd}${cmd === RUN.wf ? ' again' : ''}${tail}`
  } else if (next && next.kind === 'human') {
    const head = 'The run stopped before its end: the next step asks a person', reason = next.args && next.args.reason ? String(next.args.reason).trim() : ''
    const cut = reason.slice(0, Math.max(0, 300 - head.length - 2 - tail.length)).trimEnd()
    words = `${head}${reason ? `: ${cut}` : ''}${tail}`
  }
  if (!words || s.endsWith(words) || s.endsWith(tail) || s.endsWith(again)) return words ? s : summary
  // the script's own run-again sentence is the summary's last sentence and nothing before it: the span from the last sentence start to the final again.
  // holds no sentence end of its own; the no-record remark joins it
  const ownSpan = `(?![\\s\\S]*Run /vsdd-factory:${cmd})(?:(?![.!?]\\s)[\\s\\S])*?again\\.\\s*`
  const ownPattern = `(^|[.!?]\\s+)(Run /vsdd-factory:${cmd}${ownSpan})$`
  const own = cmd ? new RegExp(ownPattern).exec(s) : null
  const mark = ' [...]'
  let say = own ? `${own[2].trim()}${again}` : words, whole = own ? s.slice(0, own.index + own[1].length).trimEnd() : s
  // the kept sentence and the remark leave no room for a cut: the plain sentence is said and the summary cut as elsewhere
  if (say.length + 1 > 599 - mark.length) { say = words; whole = s }
  // past the result's 600 the summary is cut at a word's end and the cut is marked; the sentence stands whole at the end
  if (whole.length <= 599 - say.length) return `${whole} ${say}`.trim()
  let head = whole.slice(0, 599 - say.length - mark.length)
  head = head.lastIndexOf(' ') > 0 ? head.slice(0, head.lastIndexOf(' ')) : head
  return `${head.trimEnd()}${mark} ${say}`
}
const notOnPath = (r) => !!r && /\bvsdd_not_on_path\b/.test(String(r.error || ''))
const NOT_ON_PATH_SUMMARY =
  'vsdd_not_on_path: the session\'s shell snapshot failed as its first Bash call started, so Bash fell back to a login shell that has the plugin\'s bin directory nowhere on its path, and the vsdd call ended 127. ' +
  'Start a new session and run the command again; if it happens again, the machine is too loaded or the shell\'s start-up too slow for the snapshot\'s ten seconds.'
const REACH = { spec: ['unit', 'integration', 'system', 'spec'], plan: ['unit', 'integration', 'system', 'spec'], story: ['unit'], wave: ['unit', 'integration'], release: ['unit', 'integration', 'system'] }
function judge(findings, perimeter, waived) {
  const v = { blocking: [], advisory: [], deferred: [], spec_gaps: [] }
  for (const f of findings || []) {
    // Holdout is exempt from the location and grounding conditions (blueprint 4.10).
    const placed = f.category === 'holdout' || Boolean(f.location && f.location.path)
    // grounded === false is the tool's own mark that a finding is not grounded (topics/verdicts.md):
    // not hard, whatever its severity. An absent mark leaves the judgement to the other conditions.
    const hard = HARD.includes(f.severity) && (f.category === 'holdout' || Boolean(f.spec_ref || f.repro)) && placed && f.grounded !== false
    if ((waived || []).includes(f.key)) v.advisory.push(f)
    else if (REACH[perimeter].includes(f.scope)) (hard ? v.blocking : v.advisory).push(f)
    else if (f.scope === 'spec') (hard ? v.spec_gaps : v.advisory).push(f)
    else v.deferred.push(f)
  }
  return v
}
// ORCH-2298: the close's advisory words: how many advisory findings stand and how severe the worst
// is, and nothing of any finding — the findings themselves are read where the tool shows them,
// which walls the hidden ones. The second argument is the very waiver list the caller handed its
// loop: a finding the person waived is not counted and lifts no highest severity, a key that
// stands twice is counted once at the more severe of its ratings.
const advisoryWords = (l, ws) => { l = (l || []).filter((f) => f && !(ws || []).includes(f.key)); const rk = (f) => ({ critical: 0, high: 1, medium: 2, low: 3 })[f.severity], d = []; for (const f of l) { const g = d.find((x) => x.key === f.key); if (!g) d.push(f); else if (rk(f) < rk(g)) d[d.indexOf(g)] = f }
  l = d; return !l.length ? '' : `: nothing blocking; ${l.length} advisory, the highest ${['critical','high','medium','low'].find((s) => l.some((f) => f && f.severity === s))}` }
async function converge(c) {
  const raised = new Map()
  const waived = (c.waived || []).slice()
  const dismissed = []
  const disputed = new Set()
  const notes = new Map() // the fixer's dispute notes, by key: the arbiter sees them, no one else does
  const used = c.used || 0
  let claims = [], open = [], advisory = [], deferred = [], gaps = [], head = '', pass = 0, extra = 0
  const verdict = (outcome, reason) => ({ perimeter: c.perimeter, subject: c.subject, head, passes: pass, rounds_used: used + pass, outcome, reason, blocking: open, advisory, deferred, dismissed, coverage_missing: gaps })
  // An item that no reviewer marked checked is itself a finding, so the fixer is called and the loop can end.
  const uncovered = (item) => ({ key: `coverage:${c.subject}:${item}`, title: `Not accounted for: ${item}`, severity: 'high', category: 'coverage', scope: REACH[c.perimeter][0], owner: 'test-writer', location: { path: '' }, spec_ref: item, repro: '', observed: 'No reviewer marked this item checked.', expected: 'A test or another evidence route covers it.' })
  while (used + pass < c.cap + extra) { // the cap counts across runs
    pass++
    const r = await c.review(pass, claims, gaps)
    if (r && r.blocked) return verdict('blocked', 'reviewer_blocked'); if (!r || !r.ok) return verdict('failed', 'no_result') // a decision opens at once; not a failed run
    head = r.head
    const j = judge(r.findings, c.perimeter, waived)
    const before = new Map(claims.map((k) => [k.key, raised.get(k.key)])); j.blocking.forEach((f) => raised.set(f.key, f))
    const checked = new Map((r.claim_checks || []).map((k) => [k.key, k.outcome])); const said = new Map((r.claim_checks || []).map((k) => [k.key, typeof k.note === 'string' ? k.note : '']))
    for (const k of claims) if (checked.get(k.key) === 'withdrawn') dismissed.push({ key: k.key, by: 'reviewer', reason: 'Withdrawn on re-review.' })
    // The small rule (topics/convergence.md, row 74 term ii; ORCH-737, ORCH-829): at the perimeter `spec`, a claim of the pass before that the review leaves unresolved is open as rated
    // now while it still blocks at its rating or a higher one (A); raised again at its rating or a higher one where it no longer blocks (no anchor, no place or no grounding), it has not fallen and stays open as the pass before rated it; a rating falls only at a lower severity, still
    // blocking (B) or out of the loop where it no longer blocks (D), and then only with the claim check's sentence, which carries fell_from and fell_note; without the sentence the pass before's rating stands (C, E); F, another perimeter, and `raised` in step with the rule (C holds `was`, B and D the stamped entry) answer as the row says.
    const calmed = new Set(), LEVELS = ['critical', 'high', 'medium', 'low'], rank = (s) => LEVELS.indexOf(s)
    if (c.perimeter === 'spec') for (const k of claims) { if (['resolved', 'withdrawn'].includes(checked.get(k.key))) continue
      const was = before.get(k.key), at = j.blocking.findIndex((f) => f.key === k.key), spot = at < 0 ? j.advisory.findIndex((f) => f.key === k.key) : -1
      const now = was && (at >= 0 || spot >= 0) ? (at >= 0 ? j.blocking[at] : j.advisory[spot]) : null, note = said.get(k.key) || ''
      if (!now || rank(now.severity) <= rank(was.severity)) continue // F, or A: at its rating or a higher one, blocking or not — a lost anchor is no fall (ORCH-829)
      if (!/[^\x00-\x20\x7f-\xa0\xad\u034f\u061c\u115f\u1160\u1680\u17b4\u17b5\u180b-\u180f\u2000-\u200f\u2028-\u202f\u205f-\u206f\u2800\u3000\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufff8\u{1bca0}-\u{1bca3}\u{1d173}-\u{1d17a}\u{e0000}-\u{e0fff}]/u.test(note)) { if (at >= 0) { j.blocking[at] = was; raised.set(k.key, was) } continue } // C, E: no fall in silence; C holds the standing rating
      const stamped = { ...now, fell_from: was.severity, fell_note: note }; raised.set(k.key, stamped) // B, D: open as rated now, both ratings carried
      if (at >= 0) j.blocking[at] = stamped; else { j.advisory[spot] = stamped; calmed.add(k.key) } // D stands in the advisory list, not open
    }
    const still = claims.filter((k) => !['resolved', 'withdrawn'].includes(checked.get(k.key)) && !calmed.has(k.key)).map((k) => raised.get(k.key))
    gaps = (r.coverage_missing || []).filter((item) => !waived.includes(`coverage:${c.subject}:${item}`)); const cov = gaps.map(uncovered)
    cov.forEach((f) => raised.set(f.key, f))
    open = j.blocking.concat(still.filter((f) => f && f.category !== 'coverage' && !j.blocking.some((b) => b.key === f.key)), cov)
    advisory = j.advisory
    deferred = deferred.concat(j.deferred)
    if (j.spec_gaps.length) { open = j.spec_gaps; return verdict('blocked', 'spec_gap') }
    if (!open.length) return verdict('converged', 'clean')
    const shownOpen = c.holder ? open : open.filter((f) => !walled(f))
    if (used + pass >= c.cap + extra) {
      if (c.direct && !extra) extra = 1 // the arbiter is skipped; the extra round is the person's
      else if (extra || !c.arbitrate) break
      else if (!shownOpen.length) extra = 1 // nothing the arbiter may see: the walled findings hold, one more pass runs
      else {
        const a = await c.arbitrate(shownOpen, pass, notes)
        const ruled = new Map(((a && a.rulings) || []).map((x) => [x.key, x])); const upheld = []
        for (const f of shownOpen) {
          const x = ruled.get(f.key)
          if (x && x.ruling === 'spec_gap') { open = [f]; return verdict('blocked', 'spec_gap') }
          // Only a finding the builder disputed can be dismissed, and never a critical or security finding.
          if (x && x.ruling === 'not_defect' && disputed.has(f.key) && f.severity !== 'critical' && f.category !== 'security') {
            dismissed.push({ key: f.key, by: 'arbiter', reason: x.reason })
            waived.push(f.key)
          } else upheld.push(f)
        }
        open = c.holder ? upheld : upheld.concat(open.filter((f) => walled(f))) // the rulings left it; a walled finding stays open, never dismissed (and never left the holder's list)
        if (!open.length) return verdict('converged', 'clean')
        extra = 1
      }
    }
    const fixOpen = c.holder ? open : open.filter((f) => !walled(f)) // open as the rulings left it now, not the list before them
    const fx = fixOpen.length ? await c.fix(fixOpen, c.holder ? advisory : advisory.filter((f) => !walled(f)), pass) : { ok: true, resolutions: [] }
    if (!fx || !fx.ok) return verdict('failed', 'no_result')
    const how = new Map((fx.resolutions || []).map((x) => [x.key, x]))
    // A claim is structured data: no title, quote or fixer text; a holdout claim is the key alone. The disputed note travels only to the arbiter (P3SEAM-14), through c.arbitrate's notes map.
    claims = open.map((f) => {
      const h = how.get(f.key) || {}
      if (!c.holder && walled(f)) return { key: f.key, resolution: 'held', commit: '' } // held before any dispute: a walled key never enters disputed or notes (WR-prelude-C2-3)
      if (h.resolution === 'disputed') { disputed.add(f.key); notes.set(f.key, h.note || '') }
      if (f.category === 'holdout') return { key: f.key, resolution: h.resolution || 'fixed', commit: h.commit || '' }
      const where = f.location ? { path: f.location.path, line_start: f.location.line_start, line_end: f.location.line_end } : {}; return { key: f.key, ...where, resolution: h.resolution || 'fixed', commit: h.commit || '' }
    })
  }
  return verdict('blocked', 'cap')
}
function holdoutFindings(unit, scores, opts = {}) {
  for (const key of ['mean_min', 'stddev_max', 'must_pass_min']) // no silent default (L2-catchup-fix-1)
    if (typeof opts[key] !== 'number' || Number.isNaN(opts[key])) throw new Error(`holdoutFindings() was given no ${key}: pass the survey's config.holdout.`)
  const MEAN = opts.mean_min, SPREAD = opts.stddev_max, FLOOR = opts.must_pass_min
  const cite = opts.seed ? ` rotation seed ${opts.seed}` : ''
  const symptom = (scenario, fallback) =>
    (opts.symptoms || []).find((x) => x.scenario === scenario) || fallback
  const build = (key, title, how, repro, scenario) => ({
    key, title, severity: 'high', category: 'holdout', scope: opts.scope || 'integration',
    owner: 'product-owner', location: { path: '' }, spec_ref: ((opts.contracts || {})[scenario] || []).join(', '),
    repro, observed: how.observed, expected: how.expected,
  })
  const out = []
  for (const s of scores || []) {
    if (!s.must_pass) continue
    const score = s.ran ? s.satisfaction : 0
    if (score < FLOOR) {
      out.push(build(`holdout:${s.scenario}`,
        `Hidden scenario ${s.scenario} scored ${score.toFixed(2)}, under its floor of ${FLOOR.toFixed(2)}`,
        symptom(s.scenario, { observed: `Must-pass scenario scored ${score.toFixed(2)}.`, expected: `At least ${FLOOR.toFixed(2)}.` }),
        `${s.scenario}${cite}`, s.scenario))
    }
  }
  const ran = (scores || []).filter((s) => s.ran)
  if (ran.length) {
    const mean = ran.reduce((acc, s) => acc + s.satisfaction, 0) / ran.length
    const spread = Math.sqrt(ran.reduce((acc, s) => acc + (s.satisfaction - mean) ** 2, 0) / ran.length)
    if (mean < MEAN) {
      out.push(build(`holdout:${unit}:mean`,
        `Mean hidden-scenario satisfaction ${mean.toFixed(2)}, under the threshold of ${MEAN.toFixed(2)}`,
        symptom('mean', { observed: `Mean satisfaction ${mean.toFixed(2)}.`, expected: `At least ${MEAN.toFixed(2)}.` }),
        `${ran.length} scenarios${cite}`, 'mean'))
    }
    if (spread >= SPREAD) {
      out.push(build(`holdout:${unit}:spread`,
        `Hidden-scenario spread ${spread.toFixed(2)}, over the threshold of ${SPREAD.toFixed(2)}`,
        symptom('spread', { observed: `Standard deviation ${spread.toFixed(2)}.`, expected: `Below ${SPREAD.toFixed(2)}.` }),
        `${ran.length} scenarios${cite}`, 'spread'))
    }
  }
  return out
}
// <<< stamped:prelude // generated from workflow-lib/prelude.js by tools/build.py; do not edit between the markers

// The feature workflow (workflows/feature.md): takes a change request for the
// existing product, has the delta analysed, chooses the route through the tool,
// then delivers the change's stories on a fast route or evolves the approved
// specification to convergence on the standard one. Step names and tables are
// one home here (wf-feature.md 3.3; RW P7).

// >>> tables:feature — the routing tables of the standard route's check and
// review, read from this text by tests/workflows/feature_scenario.mjs (one
// home, not a transcription; WF wf-spec-8). Copied statement for statement
// from the specification workflow, whose check and review this one keeps.
// [part, directory under .factory, owner]; the review units of the cross-set check (D3).
const PARTS = [
  ['product', 'specs/product', 'product-owner'],
  ['architecture', 'specs/architecture', 'architect'],
  ['ux', 'specs/ux', 'ux-designer'],
  ['scenarios', 'holdout', 'product-owner'],
]
const PART_OWNERS = Object.fromEntries(PARTS.map(([part, , owner]) => [part, owner]))
const partDirs = Object.fromEntries(PARTS.map(([part, dir]) => [part, dir]))
// [prefix under .factory/, method, class], first match wins; the planner is the part's
// owner, the method the one that wrote the artifact (D6).
const FIXES = [
  ['holdout/', 'holdout-scenarios', 'holdout'],
  ['specs/product/domain/', 'domain-spec', 'spec-product'],
  ['specs/product/', 'requirements', 'spec-product'],
  ['specs/architecture/properties/', 'verification-properties', 'spec-arch'],
  ['specs/architecture/assessments/port-', 'port-assessment', 'spec-arch'],
  ['specs/architecture/assessments/', 'clone-assessment', 'spec-arch'],
  ['specs/architecture/', 'architecture', 'spec-arch'],
  ['specs/ux/design-system/', 'design-system', 'spec-ux'],
  ['specs/ux/', 'ux-spec', 'spec-ux'],
]
const partOfPrefix = (prefix) => (prefix.startsWith('specs/product/')
  ? 'product' : prefix.startsWith('specs/architecture/') ? 'architecture' : prefix.startsWith('specs/ux/') ? 'ux' : 'scenarios')
// placeOf: location.path, or the spec_ref of a coverage finding; backslashes are slashes; .
// and empty segments dropped, .. resolved; a path that leaves the root has no place (3.5). One
// wall reading with the tool's under_holdout as the oracle (WR-wf-feature-10): the place reads
// relative to the FIRST '.factory' segment, for a nested one belongs to a tree of its own, never
// the project's — so a holdout wall that a nested .factory follows is held, and the last-cut
// reading that showed it is gone.
const placeOf = (f) => {
  const raw = f && typeof f === 'object' && f.category === 'coverage' && typeof f.spec_ref === 'string' && f.spec_ref
    ? f.spec_ref
    : String(((f || {}).location || {}).path || '')
  const segs = []
  for (const seg of raw.split('\\').join('/').split('/')) {
    if (seg === '..') {
      if (!segs.length || segs[segs.length - 1] === '..') return '' // leaves the root
      segs.pop()
    } else if (seg && seg !== '.') segs.push(seg)
  }
  const at = segs.indexOf('.factory')
  return at >= 0 ? segs.slice(at + 1).join('/') : segs.join('/')
}
// shown: the place lies under the directory of product, architecture or ux. Any other
// finding is held: its text goes to the product-owner alone, its claim to no reviewer of
// the specification loop but its raiser.
const shown = (f) => {
  const p = placeOf(f)
  return p === partDirs.product || p.startsWith(`${partDirs.product}/`)
    || p === partDirs.architecture || p.startsWith(`${partDirs.architecture}/`)
    || p === partDirs.ux || p.startsWith(`${partDirs.ux}/`)
}
const rowOf = (f) => {
  if (!shown(f)) return FIXES[0] // held: the first row (the product-owner's)
  const place = placeOf(f)
  const matching = FIXES.filter(([prefix]) => place.startsWith(prefix))
  const owner = f && typeof f.owner === 'string' ? f.owner : ''
  const owned = matching.filter((row) => PART_OWNERS[partOfPrefix(row[0])] === owner)
  if (owned.length) return owned[0]
  const byOwner = FIXES.filter((row) => PART_OWNERS[partOfPrefix(row[0])] === owner)
  if (byOwner.length) return byOwner[byOwner.length - 1]
  return matching.length ? matching[0] : FIXES[0]
}
const groupsOf = (findings) => {
  const groups = [], byRow = new Map()
  for (const f of findings || []) {
    const row = rowOf(f)
    if (!byRow.has(row[0])) {
      byRow.set(row[0], { row, part: partOfPrefix(row[0]), owner: PART_OWNERS[partOfPrefix(row[0])], method: row[1], blocking: [], advisory: [] })
      groups.push(byRow.get(row[0]))
    }
    const g = byRow.get(row[0])
    if (f.severity === 'critical' || f.severity === 'high') g.blocking.push(f)
    else g.advisory.push(f)
  }
  for (const g of groups) g.advisory = g.advisory.slice(0, 10)
  return groups
}
const itemsOf = (g) => {
  const m = g && g.metrics
  return m && typeof m === 'object' && m.items && typeof m.items === 'object' && !Array.isArray(m.items) ? m.items : null
}
// The review items as the tool printed them: strings pass through unchanged, so a coverage
// row's item is the very string the tool's rebuild compares against.
const normItems = (list) => (Array.isArray(list) ? list.map((one) => String(one)) : [])
// The fix groups of a review round run in the order of what decides what, the held row last
// (ORCH-736 a); every method of FIXES stands here once (the round's own test
// feature_ingest_handovers.test.mjs holds the two equal, at 'orch-736: every method of FIXES
// stands in the order exactly once'), and a group whose method it does not name runs after
// the named ones in its old place.
const FIX_ORDER = ['requirements', 'domain-spec', 'architecture', 'verification-properties', 'port-assessment', 'clone-assessment', 'design-system', 'ux-spec', 'holdout-scenarios']

// The sentences the specification loop's fix and review tasks carry (ORCH-736 b, ORCH-736 c,
// ORCH-737; the five fixer methods hold the changer's duty until a rider moves it there).
const CHANGER_SENTENCE = 'A fix that changes a rule other files restate (a contract clause, an error entry, a decision): '
  + 'follow it through every file of your own role that restates it (Grep the specification for its id), '
  + `and name each file of another role that restates it on your summary's \`Requests:\` line with the id.`
const changedBeforeSentence = (paths) => `Changed in this round before you: ${JSON.stringify(paths)}. `
  + 'Read them first: fix a finding against its clause as it stands now, and where one of them already cured it answer `fixed` '
  + 'and say so in the note; where a file of your role restates a rule one of them changed, bring it level and list it in `artifacts`.'
const CLAIM_FILES_SENTENCE = 'A claim\'s `files` are the paths its fix wrote: read them with the claim\'s place before you answer it.'
// shown over a bare path: the place the wall reads, so a holdout path is never named to a later
// fixer nor to a reviewer among a claim's files. Beside the place, the clause the ingest review
// carries (ORCH-1776): the first-cut place reads from the FIRST `.factory` segment, so a `holdout`
// folder at the path's start, or directly behind a `.factory` segment anywhere in the path, slips
// past it - and on a file system that folds case `.Factory/holdout` is the holdout folder itself.
// Such a spelling is held too: backslashes read as slashes, dot segments resolved first, the
// segments `.factory` and `holdout` compared with their ASCII letters folded.
const holdoutSeg = (seg) => seg.replace(/[A-Z]/g, (c) => c.toLowerCase()) === 'holdout'
const factorySeg = (seg) => seg.replace(/[A-Z]/g, (c) => c.toLowerCase()) === '.factory'
const shownPath = (p) => {
  const segs = []
  for (const seg of String(p).split('\\').join('/').split('/')) {
    if (seg === '..' && segs.length && segs[segs.length - 1] !== '..') segs.pop()
    else if (seg && seg !== '.') segs.push(seg)
  }
  if (segs.length && holdoutSeg(segs[0])) return false
  if (!shown({ location: { path: String(p) } })) return false
  for (let i = 0; i + 1 < segs.length; i++)
    if (factorySeg(segs[i]) && holdoutSeg(segs[i + 1])) return false
  return true
}
// The readiness needs (P3REQ-03 part 5), one pass each, in the tool's own order:
// `vsdd planlib.READINESS` read in `planlib.READINESS_ORDER` (tie::tables holds it).
const READY = [['scaffold', 'repo-setup'], ['harness', 'toolchain'], ['ci', 'ci']]
const FAST_ROUTES = ['trivial', 'bugfix', 'hotfix']
// route-data (schemas/route-data.schema.json) as the run reads it: the gate keys
// every gate result carries plus the route's own; the three decisive ones required
// (WF-1: the schema is no prelude literal, so the script types its own view).
const ROUTE = {
  type: 'object',
  properties: {
    ...S_GATE.properties,
    route: { type: 'string', enum: ['', 'standard', 'trivial', 'bugfix', 'hotfix'] },
    amendment: { type: 'boolean' },
    readiness: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          need: { type: 'string', enum: ['story', 'scaffold', 'harness', 'ci'] },
          kind: { type: 'string' }, method: { type: 'string' }, repo: { type: 'string' },
          depends_on: { type: 'array', items: { type: 'string' } },
        },
        required: ['need', 'kind', 'method', 'repo', 'depends_on'],
      },
    },
    stories: { type: 'array' },
    reasons: { type: 'array', items: { type: 'string' } },
  },
  required: [...S_GATE.required, 'route', 'amendment', 'stories', 'readiness'],
}

// <<< tables:feature

// The second ask of the two whole-set check relays whose readers read `metrics.items` (the
// check before the review and the check after a fix round; ORCH-685, what the round
// fix-spec-loop-handovers built for spec.js): it is held to this schema, whose first anyOf
// branch - the one the prelude's lostKey reads - requires `metrics` and, inside it, `items`,
// so a passing answer that lost the review items is asked again, with the relay's own one
// retry, and when that answer too lacks them the run ends with the lost key's name: up to
// three asks in all, the ruling on fix-spec-loop-handovers-C2-1. Only a passing answer takes
// it: a refused or failing answer is taken on its first ask, with its own error or failure
// line. The second branch is the generated S_GATE, so every answer the gate legitimately
// prints stays valid for the caller's schema check; built here in the script's own body -
// the generated schemas and the prelude are not this script's to edit - with the gate's own
// shape at the root, as that check requires.
const GATE_WITH_ITEMS_STRICT = {
  ...S_GATE,
  required: [...(S_GATE.required || []), 'metrics'],
  properties: {
    ...S_GATE.properties,
    metrics: {
      ...(S_GATE.properties.metrics || {}),
      required: ['items'],
      properties: {
        ...((S_GATE.properties.metrics || {}).properties || {}),
        items: { type: 'object', description: 'The review items the reviewers are held to, by part.' },
      },
    },
  },
}
const GATE_WITH_ITEMS = { ...S_GATE, anyOf: [GATE_WITH_ITEMS_STRICT, S_GATE] }

RUN.wf = 'feature'
const a = parseArgs(args, 'request', ['intent', 'severity', 'guidance', 'amend', 'cycle', 'repo'])

// One literal builds the result on every path (3.2); R2 adds next alone. `route`
// is '' until read; `stories` fills as the run starts children.
const out = {
  workflow: 'feature', subject: '', status: '', summary: '', route: '', stories: [],
  verdicts: [], counts: { agents: RUN.agents, spikes: RUN.spikes }, notes: [],
}
const ADDED = { agents: 0 } // the agents the runStories calls charged (RX P2)
const fin = (o) => ({
  ...o,
  counts: { agents: RUN.agents, spikes: RUN.spikes },
  agents: RUN.agents - ADDED.agents,
  spent: RUN.agents,
})

// R1: a bad argument fails the run before any agent runs (3.1). `amend` is
// true, 'true', false, 'false' or absent; anything else is refused here.
let amend = false
if (a.amend === true || a.amend === 'true') amend = true
else if (!(a.amend === undefined || a.amend === null || a.amend === '' || a.amend === false || a.amend === 'false')) {
  out.status = 'failed'
  out.summary = 'Bad argument amend: true or false.'
  return fin(out)
}
const given = (v) => !(v === undefined || v === null || v === '')
const words = {}
for (const key of ['intent', 'severity', 'cycle', 'repo']) {
  // R1 here too (3.1): a given value that survives no safe() ends the run
  // before any agent, never dropped to an empty word (WR-wf-feature-3).
  if (given(a[key]) && !safe(a[key])) {
    out.status = 'failed'
    out.summary = `Bad argument ${key}: identifiers and path segments only.`
    return fin(out)
  }
  words[key] = given(a[key]) ? safe(a[key]) : ''
}

// The survey command, in this order (3.1).
const parts = ['vsdd survey feature']
if (given(a.request)) parts.push(`--request-uri ${enc(a.request)}`)
if (given(a.guidance)) parts.push(`--guidance-uri ${enc(a.guidance)}`)
if (amend) parts.push('--amend')
if (words.intent) parts.push(`--intent ${words.intent}`)
if (words.severity) parts.push(`--severity ${words.severity}`)
if (words.cycle) parts.push(`--cycle ${words.cycle}`)
if (words.repo) parts.push(`--repo ${words.repo}`) // the relay of the survey's own refusal (RX P8): no child is given a repo
parts.push('--wait 540 --json')
const SURVEY_COMMAND = parts.join(' ')

// The survey: asked twice when its first answer carries no workflow name, except
// when the tool itself was missing (E2RUN-3, as the specification workflow reads it).
phase('Survey')
const UNIT = ''
const askSurvey = () => relay('survey', UNIT, SURVEY_COMMAND, S_SURVEY, 'Survey')
let s = await askSurvey()
if (!s.workflow && !notOnPath(s)) s = await askSurvey()

// A close's answer, classified once (ORCH-119): the missing tool; silence, which is ok
// false with no status and an error that is empty or the stamped relay's own lost-answer
// sentence (named below, held to the relay by the lint); a refusal, which is ok false
// with no status and any other error; an answer with a status. Only a silent close is
// asked once more; a refusal is an answer, and the refusal's error rides whole after the
// summary through the composer.
const RELAY_LOST = 'The clerk step returned nothing, twice.'
const CLOSED_WITHOUT = 'The run finished, but the checkpoint refused the close: the cycle is not closed.'
const closeClass = (c) => {
  if (c.status) return 'answered'
  if (notOnPath(c)) return 'not_on_path'
  if (!c.ok) return (!String(c.error || '') || c.error === RELAY_LOST) ? 'silent' : 'refused'
  return 'answered'
}
// fitSummary keeps a word whole and cuts the summary to make room (ORCH-119): the summary
// alone, cut at 600 characters, when the word is empty; else the summary's first
// 600 - word.length - 1 characters, trimmed at its end, a space, the word; the word alone
// when no summary or no room is left; only a word that is itself over 600 characters is
// cut, at 600.
const fitSummary = (summary, word) => {
  const whole = String(word || '')
  const w = whole.length > 600 ? whole.slice(0, 600) : whole
  const s = String(summary || '')
  if (!w) return s.slice(0, 600)
  const room = 600 - w.length - 1
  if (!s.trim() || room < 1) return w
  return `${s.slice(0, room).trimEnd()} ${w}`
}

// end(word, why) is the one way out once a run id is known: it runs the checkpoint.
const end = async (word, why) => {
  out.status = word
  out.summary = String(why || '').slice(0, 600)
  const cmd = `vsdd checkpoint feature --run ${RUN.id}${word === 'failed' ? ' --outcome failed' : ''} --json`
  let c = await relay('close', UNIT, cmd, S_CLOSE, 'Close')
  let kind = closeClass(c)
  if (kind === 'silent') { // a close that printed nothing is asked once more (R11)
    c = await relay('close-2', UNIT, cmd, S_CLOSE, 'Close')
    kind = closeClass(c)
    if (kind === 'silent') {
      out.status = 'failed'
      out.summary = notOnPath(c)
        ? NOT_ON_PATH_SUMMARY
        : `The checkpoint did not answer for run ${RUN.id}; the run lock may still be held.`
      return fin(out)
    }
  }
  if (kind === 'not_on_path') { // the missing tool keeps its remedy (E2RUN-3)
    out.status = 'failed'
    out.summary = NOT_ON_PATH_SUMMARY
    return fin(out)
  }
  if (kind === 'refused') { // a refusal is an answer; its error rides whole (ORCH-119)
    out.status = 'failed'
    out.summary = word === 'done'
      ? `${CLOSED_WITHOUT} ${String(c.error || '').slice(0, 600 - CLOSED_WITHOUT.length - 1).trimEnd()}`.trimEnd()
      : fitSummary(String(why || ''), c.error)
    return fin(out)
  }
  out.status = c.status // the checkpoint's word is the run's
  out.progress = c.progress
  out.decisions = c.decisions
  out.next = c.next
  // M4 is the done path's word (R10): a run that stopped for another reason keeps its own
  // summary, whatever the checkpoint answered. Only a run whose loops spoke can be
  // contradicted by it: a fast route carries no verdict, and its own summary stands (WR-wf-feature-12).
  if (word === 'done' && c.status === 'partial' && !(c.decisions || []).length && out.verdicts.length) {
    const words = out.verdicts.map((v) => v.outcome).join(', ')
    out.summary = `The review ended (${words}), but the checkpoint answered partial and opened no decision.`
  }
  if (!c.ok && String(c.error || '').trim()) { // a held close keeps its reason whole (ORCH-119)
    out.summary = fitSummary(out.summary, c.error)
  }
  out.summary = withStoppedWords(out.status, out.summary, out.next) // ORCH-765: the next step named, the records unread
  return fin(out)
}

let set = null // {sha, items} — the passing cross-set check the review works from
let fixerStopped = '', checkStopped = ''
let scenariosEntry = null // the passing spec entry the scenario loop works from (D6)
const raisedBy = new Map() // finding key -> the step name of the reviewer that raised it
const heldKeys = new Set() // findings whose claim reaches no reviewer of the specification loop
// The last fix round's steps, as the pass before a review wrote them: what each was handed,
// what its resolutions held, which shown paths its artifacts named (ORCH-737's claim files).
let loopFixSteps = []
const M1 = 'vsdd gate spec printed no review items (metrics.items).'
const M2 = 'vsdd feature route answered no usable route.'
const M5 = (need) => `The readiness step for ${need} returned no admitted chore.`
const M6 = 'The survey named no change request (config.frame.request).'
const M7 = (ids) => `Stories ${ids.join(', ')} are held elsewhere or wait for a decision: nothing is drafted until they are delivered.`
const failuresOf = (g) => ((g || {}).failures || []).join('; ').slice(0, 600)

try {
  const unmet = s.ok ? (s.preconditions || []).filter((p) => !p.met) : []
  if ((!s.ok || unmet.length) && !s.run_id) {
    // Nothing opened: the reason is the survey's, and no lock is held (R2).
    const why = notOnPath(s) ? NOT_ON_PATH_SUMMARY : String(s.error || unmet.map((p) => `${p.name}: ${p.detail}`).join('; '))
    return fin({ ...out, status: 'blocked', summary: why.slice(0, 600), next: s.next })
  }
  RUN.id = s.run_id; RUN.dir = s.project_dir; RUN.root = s.plugin_root
  if (!s.ok || unmet.length) {
    // A refusal that still holds a run id: close the run as failed (R3).
    return end('failed', s.error || unmet.map((p) => `${p.name}: ${p.detail}`).join('; '))
  }
  // tier_override arrives typed: S_SURVEY's own schema (config required; tier_override null
  // or {model, effort}, both strings) refuses a bad answer at the agent call, and a clerk
  // that returns nothing usable twice leaves the relay's empty object (ok false, no
  // run_id), which ends on R2 — not the step-results rule, which passes a result with no
  // step identity unstored. R4's tier half is therefore unreachable through the typed
  // survey and is not coded, as the specification workflow records (WR-wf-spec-7).
  RUN.tier = s.config.tier_override || null
  applyLimits(s.limits) // an unknown key fails the run through the close (R3)

  const config = s.config || {}
  out.notes = Array.isArray(config.notes) ? config.notes : [] // ORCH-199: the survey's config.notes reaches the run's result
  const frame = config.frame && typeof config.frame === 'object' ? config.frame : {}
  const revise = config.revise && typeof config.revise === 'object' ? config.revise : {}
  const guidanceText = typeof config.guidance === 'string' ? config.guidance : ''
  const surveyDone = Array.isArray(s.done) ? s.done : []
  const cyc = safe(s.cycle) ? ` --cycle ${safe(s.cycle)}` : ''
  const gatePart = (part) => `gate spec --only ${part}${cyc}`
  const amendMark = frame.amendment === true
  const CR = typeof frame.request === 'string' ? safe(frame.request) : ''
  const INTENT = typeof frame.intent === 'string' ? frame.intent : words.intent
  const SEVERITY = typeof frame.severity === 'string' ? frame.severity : words.severity

  // R4: outside an amendment run the survey named no usable change request. A run the
  // person sent with amend holds on to 5.1's other answer: the relay decides (R6), for
  // the tool keeps no analysis for an amendment it did not mark (WR-wf-feature-13).
  if (!amendMark && !amend && !CR) return end('blocked', M6)

  // What every non-clerk task opens with (3.3): the change request, the change
  // analysis the delta step wrote, the specification directories and review rules,
  // the amendment mark, and the person's word (WS 3.3's W).
  const DR = `${RUN.dir}/.factory/cycles/${safe(s.cycle)}/units/feature.json`
  // Q names the cycle's own request whenever the survey gives one, and the
  // amendment's requests sentence stands beside it, never in its place,
  // worded so an empty set is no surprise (ORCH-237, the ruling's rider).
  // The amendment form still follows the argument (plan 3.3 'with amend',
  // WR-wf-feature-C1-1): a run the person sent with amend that the survey
  // did not mark opens its tasks with the amendment's sentence; a run with
  // neither a request nor an amendment keeps M6 and the relay (R4, R6).
  const Q = (amendMark || amend)
    ? `${CR ? `Change request ${CR}. ` : ''}Amendment requests, if any, are the change requests under ${RUN.dir}/.factory/requests whose frontmatter holds amendment: true, cycle: ${safe(s.cycle)} and status: active.`
    : `Change request ${CR}.`
  // The review loop's reviewers have no shell and read paths as given
  // (their method says so): the request is named at the path it stands at,
  // whenever the survey gives one (ORCH-236 clause 3; the confirmed gap
  // fix-feature-brief-C1-1 — a reviewer left with the id alone reports it
  // as an id resolving to no file).
  const RP = CR ? ` The change request is at ${RUN.dir}/.factory/requests/${CR}.md.` : ''
  const HOLDOUT = 'Holdout directory: .factory/holdout.'
  // The opener names the brief only when the survey's frame says one stands
  // (config.frame.brief, ORCH-236 clause 1, read from the registry and the
  // disk); a frame without the key is read as no brief — the tool that
  // ships with the script always writes the key.
  const BRIEF = typeof frame.brief === 'string' && frame.brief ? frame.brief : ''
  const NO_BRIEF = 'This project has no brief: its specification was recovered from the code. The change request and the change analysis are what the specification is judged against.'
  const dirsOf = (dirs) => (dirs && dirs.length ? dirs : PARTS.filter(([p]) => p !== 'scenarios').map(([p]) => p))
    .map((p) => `${p} .factory/${partDirs[p]}`).join(', ')
  // The scenario-reviewer's wall denies the spec-arch class the review rules
  // live in (policy/walls.toml), so its task is built with rules false and
  // names no review rules (ORCH-257).
  const W = (extra, dirs, rules = true) => [
    BRIEF
      ? `Specification directories: ${dirsOf(dirs)}; the brief at ${BRIEF}.`
      : `Specification directories: ${dirsOf(dirs)}. ${NO_BRIEF}`,
    rules && typeof config.review_rules === 'string' && config.review_rules ? `Review rules: ${config.review_rules}.` : '',
    amendMark
      ? `This run amends an approved specification: change what ${BRIEF ? 'the brief' : 'the request'} and the direction ask; retire, never delete.`
      : '',
    guidanceText ? `Direction from the person: ${guidanceText}.` : '',
    revise && typeof revise.note === 'string' && revise.note ? `Direction from the person: ${revise.note}.` : '',
    extra || '',
  ].filter(Boolean).join(' ')

  const todo = (name) => !surveyDone.includes(name)
  const starts = (u) => !!u && u && u.position !== 'delivered' && !(u.blocked && u.blocked.open)
  const STARTED = new Set() // a unit started in this run is never started again
  const units = Array.isArray(s.units) ? s.units : []
  const fresh = (list) => (Array.isArray(list) ? list : []).filter((u) => u && u.id && !STARTED.has(u.id) && starts(u))

  // One delivery: start the batch's fresh units, keep every child's result, and
  // stop the run on R8's first case that holds. A child that threw answers a
  // failed result of its own, so nothing here can be silenced.
  const deliverBatch = async (list) => {
    const batch = fresh(list)
    if (!batch.length) return null
    const before = RUN.agents
    const r = await runStories(batch)
    for (const one of batch) STARTED.add(one.id)
    ADDED.agents += RUN.agents - before
    for (const res of r.results || []) {
      out.stories.push({ subject: res.subject, status: res.status, pr: res.pr || '', merged_sha: res.merged_sha || '' })
      if (res.status !== 'done') {
        return end(res.status === 'failed' ? 'failed' : res.status === 'needs_human' ? 'needs_human' : 'blocked',
          `Story ${res.subject}: ${res.summary || ''}`)
      }
    }
    if ((r.skipped || []).length) return end('partial', `${r.skipped.length} stories are left for the next run.`)
    return null
  }

  // ---- earlier stories (D3), outside an amendment run, before delta and the relay ----
  if (!amendMark) {
    const live = units.filter(starts)
    const elsewhere = Array.isArray(s.elsewhere)
      ? s.elsewhere.map((one) => String((one || {}).story || '')).filter(Boolean)
      : []
    const held = [...new Set([...elsewhere, ...units.filter((u) => u && u.blocked && u.blocked.open).map((u) => String(u.id || '')).filter(Boolean)])]
    if (live.length) {
      const stop = await deliverBatch(live)
      if (stop) return stop
    }
    // A listed story held elsewhere or waiting on a decision: nothing is drafted (P7).
    if (held.length) return end('partial', M7(held))
  }

  // ---- delta (3.3): the architect analyses the change and closes with the route -----
  phase('Delta')
  let deltaData = null
  if (todo('delta')) {
    const d = await gated('architect', 'delta', UNIT,
      `${Q} ${W(`The change is intent ${INTENT || 'as the analysis reads it'} of severity ${SEVERITY || 'none'}. `
        + `Analyse the change: the contracts it changes and adds, the modules it touches and which are critical, `
        + `whether a user-visible surface changes, the repositories it touches, and the count of files it estimates. `
        + `Return every key of the analysis.`)}`,
      'route', { phase: 'Delta', method: 'delta-analysis', closing: `feature route --run ${RUN.id}`, data: S_DELTA_DATA })
    if (d.status !== 'done') return end(d.status === 'failed' ? 'failed' : 'blocked', d.summary)
    deltaData = d.data || {}
  }

  // ---- the route: the tool's own word, read by a clerk (D1) --------------------------
  let routeWord = ''
  let readinessList = []
  if (amendMark) {
    routeWord = 'standard' // a run that holds the amendment is standard, with no call (CL-R1)
  } else {
    const ra = await relay('route', UNIT, `vsdd feature route --run ${RUN.id} --wait 540 --json`, ROUTE, 'Delta')
    // R6, each form; the result is never silently adopted.
    const usable = !!ra.ok && ra.passed !== false && FAST_ROUTES.concat(['standard']).includes(ra.route)
      && Array.isArray(ra.readiness)
      && ra.readiness.every((one) => one && (one.need === 'story' || READY.some(([need]) => need === one.need)))
    if (!usable) return end('blocked', String(ra.error || failuresOf(ra) || M2).slice(0, 600))
    routeWord = ra.route
    readinessList = ra.readiness
  }
  out.route = routeWord

  // ---- the fast routes: readiness chores, then the change's own stories --------------
  if (FAST_ROUTES.includes(routeWord)) {
    phase('Stories')
    for (const [need, method] of READY) {
      // One pass a (need, repo) item of the route's readiness (D2; the widening's
      // widen-hub-gates-r2-C1-1): at a hub a need can stand once a member, and each
      // member's item is its own pass, keyed with the member and naming it to the
      // story-writer, so the plan gate's `repo:` rule is met for every member. A
      // single project's item carries no repo: its key and task are as they always
      // were (the binder reads both shapes of the name against the READY table).
      // No `each` here: E4 would hold the pass for the later needs. The chore is
      // delivered alone before the next item is read.
      const items = readinessList.filter((one) => one && one.need === need)
      for (const item of items) {
        const repo = item && typeof item.repo === 'string' ? item.repo : ''
        const key = repo ? `readiness-${need}-${repo}` : `readiness-${need}`
        if (!todo(key)) continue
        const task = 'Write the one readiness chore story for ' + need + ': kind chore, impl_method ' + method + (repo ? ', repo: ' + repo : '') + ', and no other. In the closing command <id> is that story.'
        const r = repo
          ? await gated('story-writer', `readiness-${need}-${repo}`, UNIT, `${Q} The change analysis is at ${DR}. ${W(task)}`, 'plan',
            { phase: 'Stories', method: 'story', closing: `gate plan --story <id> --run ${RUN.id}`, data: S_STORY_DRAFT_DATA })
          : await gated('story-writer', `readiness-${need}`, UNIT, `${Q} The change analysis is at ${DR}. ${W(task)}`, 'plan',
            { phase: 'Stories', method: 'story', closing: `gate plan --story <id> --run ${RUN.id}`, data: S_STORY_DRAFT_DATA })
        if (r.status !== 'done') return end(r.status === 'failed' ? 'failed' : 'blocked', r.summary)
        // R7: the passing entry's subject is the story; it is one admitted unit, a
        // chore of the need's method, or the pass named nothing usable.
        const passedEntry = (r.gates || []).find((g) => g.gate === 'plan' && g.passed)
        const mine = ((r.data || {}).units || []).filter((u) => passedEntry && u && u.id === passedEntry.subject)
        if (mine.length !== 1 || mine[0].kind !== 'chore' || mine[0].impl_method !== method) {
          return end('blocked', M5(need))
        }
        const stop = await deliverBatch([mine[0]])
        if (stop) return stop
      }
    }
    // ORCH-763: what the plan gate could not check of the change's own stories (no module map it
    // can read; a contract whose subsystem no module carries) is a sentence of a passing plan
    // entry's metrics.route_warnings. Each becomes a line of the run's notes, once, after the
    // survey's, and the done summary says the notes hold it: the gate said it and refused nothing.
    const unchecked = []
    if (todo('story-draft')) {
      const storyNeed = readinessList.find((one) => one && one.need === 'story')
      const kind = storyNeed && storyNeed.kind ? storyNeed.kind : 'feature'
      const sd = await gated('story-writer', 'story-draft', UNIT,
        `${Q} The change analysis is at ${DR}. ${W(`Write the change's own stories, kind ${kind}, and no readiness chore.`)}`,
        'plan', { phase: 'Stories', method: 'story', closing: `gate plan --story <id> --run ${RUN.id}`, data: S_STORY_DRAFT_DATA, each: 'story' })
      if (sd.status !== 'done') return end(sd.status === 'failed' ? 'failed' : 'blocked', sd.summary)
      for (const g of Array.isArray(sd.gates) ? sd.gates : []) {
        if (!g || g.gate !== 'plan' || g.passed !== true) continue
        const said = g.metrics && Array.isArray(g.metrics.route_warnings) ? g.metrics.route_warnings : []
        for (const w of said) if (typeof w === 'string' && w.trim() && !unchecked.includes(w)) unchecked.push(w)
      }
      if (unchecked.length) out.notes = [...out.notes, ...unchecked.filter((w) => !out.notes.includes(w))]
      const stop = await deliverBatch((sd.data || {}).units || [])
      if (stop) return stop
    }
    const told = unchecked.length
      ? ` The notes hold what the plan gate could not check of the stories' contracts against the module map (${unchecked.length} line${unchecked.length === 1 ? '' : 's'}).`
      : ''
    return end('done', `The change is delivered; the checkpoint closes the cycle.${told}`)
  }

  // ---- the standard route: the specification evolves, then the check and review ------
  phase('Evolve')
  if (todo('evolve')) {
    const e = await step('product-owner', 'evolve', UNIT,
      `${Q} The change analysis is at ${DR}. ${W('Write the specification delta the change implies: the contracts, the requirements and the error taxonomy as the change leaves them.')}`,
      { phase: 'Evolve', method: 'spec-delta' })
    if (e.status !== 'done') return end(e.status === 'failed' ? 'failed' : 'blocked', e.summary)
  }
  // Which evolve steps this run skips is read from data in hand (5.1): a key
  // absent, or of another type, means the step it would skip runs.
  const idleBy = (changed, added_) => Array.isArray(changed) && Array.isArray(added_) && changed.length === 0 && added_.length === 0
  const contractsIdle = deltaData ? idleBy(deltaData.contracts_changed, deltaData.contracts_added) : false
  const uiQuiet = deltaData ? deltaData.ui === false : false
  // A run whose architecture stage was already done reads the two lists from
  // the frame (D5; ORCH-204): the survey hands it the stored data of the
  // newest done evolve-architecture record, or the not-established form.
  const storedFrame = frame && frame.architecture && typeof frame.architecture === 'object' && !Array.isArray(frame.architecture) ? frame.architecture : {}
  let archData = storedFrame
  const clonesSkip = () => Array.isArray(archData.clones_required) && archData.clones_required.length === 0
  const portSkip = () => Array.isArray(archData.port_candidates) && archData.port_candidates.length === 0
  // A list in hand is named; no list in hand is not a missing input: the step
  // is told to establish the answer from the architecture and the brief, or,
  // on a project without a brief, from the architecture and the change
  // request (ORCH-204, ORCH-270); the words follow the opener's BRIEF. The
  // word `undefined` and 'not in hand' are typed into no task.
  const inHand = (v) => (Array.isArray(v) ? JSON.stringify(v)
    : `establish it from the architecture and ${BRIEF ? 'the brief' : 'the change request'}`)
  const EVOLVE_TASK = 'If the change analysis shows nothing of yours changes, write nothing.'
  const jobs = []
  // The architect's thunk runs when any of the architect's own four steps is todo
  // (WR-wf-feature-13); which of them run is decided inside, from the data in hand.
  if (todo('evolve-architecture') || todo('evolve-properties') || todo('evolve-clones') || todo('evolve-port')) {
    // The architect's own steps, in turn, each asking its todo() and reading the
    // data this run has in hand; the assessments like the specification's, over
    // this run's evolve-architecture data (D2, 5.1).
    jobs.push(async () => {
      if (todo('evolve-architecture')) {
        const r = await step('architect', 'evolve-architecture', UNIT,
          `${Q} The change analysis is at ${DR}. ${W(`Write the architecture the delta implies. Scope: delta. Return data.clones_required and data.port_candidates ALWAYS, an empty list where the delta brings no service to clone and no reference implementation to port from. ${EVOLVE_TASK}`)}`,
          { phase: 'Evolve', method: 'architecture', data: S_ARCHITECTURE_DATA })
        if (r.status !== 'done') return r
        archData = r.data || {}
      }
      if (!contractsIdle && todo('evolve-properties')) {
        const r = await step('architect', 'evolve-properties', UNIT,
          `${Q} The change analysis is at ${DR}. ${W(`Write the verification properties the delta implies. ${EVOLVE_TASK}`)}`,
          { phase: 'Evolve', method: 'verification-properties' })
        if (r.status !== 'done') return r
      }
      if (!clonesSkip() && todo('evolve-clones')) {
        const r = await step('architect', 'evolve-clones', UNIT,
          `${Q} The change analysis is at ${DR}. ${W(`Assess the service clones to write: ${inHand(archData.clones_required)}. Research directory: .factory/research. Analysis directory: .factory/analysis. ${EVOLVE_TASK}`)}`,
          { phase: 'Evolve', method: 'clone-assessment' })
        if (r.status !== 'done') return r
      }
      if (!portSkip() && todo('evolve-port')) {
        const r = await step('architect', 'evolve-port', UNIT,
          `${Q} The change analysis is at ${DR}. ${W(`Assess the reference implementations to port from: ${inHand(archData.port_candidates)}. Analysis directory: .factory/analysis. ${EVOLVE_TASK}`)}`,
          { phase: 'Evolve', method: 'port-assessment' })
        if (r.status !== 'done') return r
      }
      return { status: 'done', summary: '' }
    })
  }
  if (!contractsIdle && todo('evolve-scenarios')) {
    jobs.push(async () => {
      const r = await step('product-owner', 'evolve-scenarios', UNIT,
        `${Q} The change analysis is at ${DR}. ${W(`Write the hidden scenarios the delta implies, each citing the contracts it exercises, under .factory/holdout. ${HOLDOUT} ${EVOLVE_TASK}`)}`,
        { phase: 'Evolve', method: 'holdout-scenarios' })
      if (r.status !== 'done') return r
      return { status: 'done', summary: '' }
    })
  }
  if (!uiQuiet && todo('evolve-ux')) {
    jobs.push(async () => {
      const r = await step('ux-designer', 'evolve-ux', UNIT,
        `${Q} The change analysis is at ${DR}. ${W(`Write the UX specification the delta implies: the screens and the design system as the change leaves them. ${EVOLVE_TASK}`)}`,
        { phase: 'Evolve', method: 'ux-spec' })
      if (r.status !== 'done') return r
      return { status: 'done', summary: '' }
    })
  }
  if (jobs.length) {
    const rs = await parallel(jobs)
    for (const r of rs) { // R5: the first step in the table's order that is not done
      if (!r) return end('failed', 'A stage of the run ended in an error.')
      if (r.status && r.status !== 'done') return end(r.status === 'failed' ? 'failed' : 'blocked', r.summary)
    }
  }

  // ---- the cross-set check (3.4; the specification workflow's, statement for statement)
  if (todo('checks') || todo('review')) {
    phase('Checks')
    let rounds = 0
    for (let clerks = 1; clerks <= 3; clerks++) {
      // ORCH-685: the gate's own schema first; a passing answer that carries no
      // metrics.items is asked once more under the same step name, held to the items
      // schema whose lost-key error names metrics.items. A refused or failing answer
      // is taken on its first ask.
      const relayName = clerks === 1 ? 'checks' : `checks-${clerks}`
      let g = await relay(relayName, UNIT, `vsdd gate spec${cyc} --wait 540 --json`, S_GATE, 'Checks')
      if (g.ok && g.passed && !itemsOf(g)) g = await relay(relayName, UNIT, `vsdd gate spec${cyc} --wait 540 --json`, GATE_WITH_ITEMS, 'Checks')
      if (!g.ok) return end('blocked', String(g.error || 'the cross-set check could not run').slice(0, 600))
      const items = itemsOf(g)
      if (g.passed) {
        if (!items) return end('blocked', M1)
        set = { sha: String(g.sha || ''), items }
        break
      }
      const groups = groupsOf(g.findings || [])
      // Walled findings are no findings to the clerk, who may not see them: the gate prints
      // their count as metrics.walled and one failure line. Their fix is the first row's
      // (the product-owner's holdout-scenarios step), inside the same two-round bound;
      // when the gate's own findings already made that group, the count and the wall line
      // join it, so one round dispatches the step once.
      const walledCount = g.metrics && typeof g.metrics.walled === 'number' ? g.metrics.walled : 0
      if (walledCount > 0) {
        const wallLine = (g.failures || []).find((one) => /holdout wall/.test(String(one))) || ''
        const held = groups.find((grp) => grp.row[0] === FIXES[0][0])
        if (held) {
          held.walled = walledCount
          held.wallLine = wallLine
        } else {
          groups.push({
            row: FIXES[0], part: partOfPrefix(FIXES[0][0]), owner: PART_OWNERS[partOfPrefix(FIXES[0][0])],
            method: FIXES[0][1], blocking: [], advisory: [], walled: walledCount, wallLine,
          })
        }
      }
      if (groups.length) {
        if (rounds >= 2) return end('blocked', failuresOf(g)) // failing after two fix rounds
        rounds++
        for (const grp of groups) {
          const wallTell = grp.walled
            ? `The cross-set check holds ${grp.walled} findings inside the holdout wall; it printed no finding for them. ${grp.wallLine} Fix the holdout scenarios they measure, or dispute with evidence.`
            : ''
          const findTell = (grp.blocking.length || grp.advisory.length)
            ? `The cross-set check reports these findings of the ${grp.part} part: ${JSON.stringify(grp.blocking)}. `
              + `Fix each, or dispute it with evidence. Cheaper improvements of the same part: ${JSON.stringify(grp.advisory)}.`
            : ''
          const tell = [wallTell, findTell].filter(Boolean).join(' ')
          const r = await gated(grp.owner, `checks-fix-${grp.method}-r${rounds}`, UNIT,
            `${Q} The change analysis is at ${DR}. ${W(tell)}`,
            'spec', { phase: 'Checks', method: grp.method, closing: gatePart(grp.part), data: S_FIX_DATA })
          if (r.status !== 'done') return end(r.status === 'failed' ? 'failed' : 'blocked', r.summary)
        }
        continue // the clerk measures again
      }
      // A failure that routes nothing, or a check that names nothing at all — no shape the
      // real gate makes — ends the run either way: the run never adopts an unnamed check.
      if ((g.failures || []).length) return end('blocked', failuresOf(g))
      return end('blocked', M1)
    }
  }

  // ---- the review loops (3.5; the specification workflow's, statement for statement) --
  // claimRoute: the reviewer of a pass that hears one claim — the whole desk routes
  // (C1-1): the desk's adversaries first, so a coverage claim keeps the part's
  // adversary and the fallback stays the first adversary.
  const claimRoute = (claim, pass, routes) => {
    const key = claim.key
    if (key.startsWith('coverage:')) {
      const item = key.slice(('coverage:' + UNIT + ':').length)
      const row = rowOf({ category: 'coverage', spec_ref: item, location: { path: item } })
      const part = partOfPrefix(row[0])
      const hit = routes.find(([, p]) => p === part)
      if (hit) return hit[0]
    }
    // raisedBy holds the raiser's name at its own pass; the claim is heard this pass.
    const raiser = (raisedBy.get(key) || '').replace(/-p\d+$/, `-p${pass}`)
    if (routes.some(([name]) => name === raiser)) return raiser
    return routes.length ? routes[0][0] : ''
  }

  // The close's advisory words (ORCH-2298): worded from the specification loop where it is the
  // run's one loop, and again from both where the scenario loop ran; the clause stands only where
  // every loop the run ran converged; empty where no review loop ran, so a clean close says as
  // before.
  let advice = '', specAdvice = [], specConverged = false
  if (todo('review')) {
    // The specification loop: one adversary per part with items, the ui-reviewer for ux.
    phase('Review')
    // The rounds the loop used before this run: the value the fix round's "last" test reads
    // (ORCH-735); read once, never typed.
    const specUsed = typeof s.rounds_used === 'number' ? s.rounds_used : 0
    const v = await converge({
      perimeter: 'spec', subject: UNIT, cap: RUN.limits.passes, used: specUsed,
      waived: Array.isArray(s.waived) ? s.waived : [], holder: true,
      review: async (pass, claims, gaps) => {
        const itemsGiven = !!set.items
        // With items the review runs one adversary per part whose items are not empty;
        // without them (the check gave none), the first adversary reviews the whole set.
        const wanted = itemsGiven
          ? PARTS.filter(([p]) => p !== 'scenarios').filter(([p]) => (set.items[p] || []).length > 0)
          : [PARTS[0]]
        if (itemsGiven && !wanted.length) {
          checkStopped = M1 // an item list with nothing on it dispatches no reviewer
          return { ok: false }
        }
        // One desk of [step, part, agent] rows indexes the results, the claims and the
        // coverage alike; the coverage is counted from the adversaries' rows only.
        const desk = wanted.map(([p]) => ({ name: `review-${p}-l1-p${pass}`, part: p, ui: false }))
        if (itemsGiven && (set.items.ux || []).length) desk.push({ name: `review-ui-l1-p${pass}`, part: 'ux', ui: true })
        // Each reviewer hears only the claims of findings it raised; a held finding's
        // claim rides its raiser's prompt alone and reaches no other reviewer.
        const claimsByName = new Map(desk.map(({ name }) => [name, []]))
        // A claim handed to a reviewer carries `files`: the paths its fix wrote (ORCH-737) - the
        // artifacts of the pass-before fix step whose resolutions hold the key, else the step
        // that was handed the finding, else none. A held claim stays a key and a resolution and
        // gets no files.
        const filesOf = (key) => {
          const fixStep = loopFixSteps.find((st) => st.resolutions.some((x) => x && x.key === key))
            || loopFixSteps.find((st) => st.handed.includes(key))
          return fixStep ? fixStep.files : []
        }
        for (const claim of claims) {
          const raiser = (raisedBy.get(claim.key) || '').replace(/-p\d+$/, `-p${pass}`)
          if (heldKeys.has(claim.key)) {
            if (claimsByName.has(raiser)) claimsByName.get(raiser).push(claim)
            continue
          }
          const who = claimRoute(claim, pass, desk.map((d) => [d.name, d.part]))
          if (claimsByName.has(who)) claimsByName.get(who).push({ ...claim, files: filesOf(claim.key) })
        }
        // The claims sentence, with the one sentence on a claim's files where claims are handed
        // (ORCH-737): a first pass's task is the base's, word for word.
        const claimsSentence = (name) => {
          const handed = claimsByName.get(name) || []
          return `Claims to verify from the last pass: ${JSON.stringify(handed)}.` + (handed.length ? ` ${CLAIM_FILES_SENTENCE}` : '')
        }
        const itemsOfPart = (p) => (itemsGiven ? normItems(set.items[p]) : [])
        const gapsOf = (p) => gaps.filter((item) => itemsOfPart(p).includes(item))
        const jobsHere = []
        for (const { name, part, ui } of desk) {
          // Every task of the review loop names the cycle's change request
          // and the change analysis's path, with or without a brief
          // (ORCH-236 clause 3): a reviewer of an amended specification
          // judges it against what was asked.
          const task = `${Q}${RP} The change analysis is at ${DR}. ` + W(ui
            ? `Review the UX specification under .factory/specs/ux with the heuristics lens. Review items: ${itemsOfPart('ux').join(', ') || 'nothing'}. `
              + `The commit under review: ${set.sha}. Name the owner of each finding as your method directs. `
              + `${claimsSentence(name)} Not yet covered: ${gapsOf('ux').join(', ') || 'nothing'}.`
            : `Review the ${part} specifications under .factory/${partDirs[part]} as they stand at the commit under review. `
              + `Review items: ${itemsOfPart(part).join(', ') || 'nothing'}. The commit under review: ${set.sha}. `
              + 'Name the owner of each finding as your method directs. '
              + `${claimsSentence(name)} `
              + `Not yet covered: ${gapsOf(part).join(', ') || 'nothing'}.`)
          if (ui) {
            jobsHere.push(() => step('ui-reviewer', `review-ui-l1-p${pass}`, UNIT, task,
              { phase: 'Review', method: 'ui-review', data: S_REVIEW_DATA, loop: 1, pass }))
          } else {
            jobsHere.push(() => step('adversary', `review-${part}-l1-p${pass}`, UNIT, task,
              { phase: 'Review', method: 'review-specs', data: S_REVIEW_DATA, loop: 1, pass }))
          }
        }
        const rs = await parallel(jobsHere)
        if (rs.some((r) => r && r.status === 'blocked')) return { ok: false, blocked: true } // a reviewer refused
        if (rs.some((r) => !r || r.status !== 'done')) return { ok: false }
        if (rs.some((r) => (r.data || {}).reviewed_sha !== set.sha)) return { ok: false } // another commit
        const seen = new Map()
        rs.forEach((r, i) => {
          const d = desk[i]
          if (!d) return
          for (const f of (r.data && r.data.findings) || []) raisedBy.set(f.key, d.name)
          // An adversary's row accounts for an item; the ui-reviewer's does not.
          if (!d.ui) seen.set(d.part, (r.data && r.data.coverage) || [])
        })
        const coverageMissing = []
        for (const [p] of wanted) {
          const rows = seen.get(p) || []
          for (const item of itemsOfPart(p)) {
            if (!rows.some((c) => c.item === item && (c.state === 'checked' || c.state === 'not_checkable'))) coverageMissing.push(item)
          }
        }
        return {
          ok: true, head: set.sha,
          findings: rs.flatMap((r) => (r.data && r.data.findings) || []),
          claim_checks: rs.flatMap((r) => (r.data && r.data.claim_checks) || []),
          coverage_missing: coverageMissing,
        }
      },
      fix: async (open0, advisory, pass) => {
        const resolutions = []
        // The loop's last fix round - the one after which only the cap's last pass can run, where
        // the rounds used before the run plus this pass plus one meets the cap (the specification
        // perimeter has no arbiter: no round can follow that pass) - hands the fixers no advisory
        // finding: a cheaper improvement never costs the loop its end (ORCH-735). A row whose
        // findings of the pass are all advisory is then not dispatched at all.
        const lastRound = specUsed + pass + 1 >= RUN.limits.passes
        // The groups run in the order of what decides what, the held row last (ORCH-736 a).
        const orderOf = (method) => {
          const at = FIX_ORDER.indexOf(method)
          return at < 0 ? FIX_ORDER.length : at
        }
        const groups = groupsOf([...(open0 || []), ...(lastRound ? [] : (advisory || []))])
          .sort((x, y) => orderOf(x.method) - orderOf(y.method)) // stable: a group of no named method keeps its old place
        // What the round wrote before each fixer, and what each step answered: a later fixer is
        // told the paths written before it (ORCH-736 b); a claim carries its fix's paths
        // (ORCH-737). Paths only - no free text of a fixer travels.
        const changed = []
        const changedSeen = new Set()
        loopFixSteps = []
        for (const grp of groups) {
          for (const f of grp.blocking) if (!shown(f)) heldKeys.add(f.key)
          for (const f of grp.advisory) if (!shown(f)) heldKeys.add(f.key)
          const tell = [
            `${Q} The change analysis is at ${DR}. ${W(`Fix each blocking finding, or dispute it with evidence: ${JSON.stringify(grp.blocking)}. `
              + `Cheaper improvements: ${JSON.stringify(grp.advisory)}.`)}`,
            CHANGER_SENTENCE,
            changed.length ? changedBeforeSentence(changed) : '',
          ].filter(Boolean).join(' ')
          const r = await gated(grp.owner, `fix-${grp.method}-l1-p${pass}`, UNIT, tell,
            'spec', { phase: 'Review', method: grp.method, closing: gatePart(grp.part), data: S_FIX_DATA, loop: 1, pass })
          if (r.status !== 'done') {
            if (r.status === 'blocked') fixerStopped = r.summary // a decision opens at the checkpoint
            return { ok: false }
          }
          const arts = Array.isArray(r.artifacts) ? r.artifacts.filter((one) => typeof one === 'string') : []
          loopFixSteps.push({
            resolutions: (((r.data || {}).resolutions) || []),
            handed: [...grp.blocking, ...grp.advisory].map((f) => f.key),
            files: arts.filter(shownPath),
          })
          for (const p of arts) if (shownPath(p) && !changedSeen.has(p)) { changedSeen.add(p); changed.push(p) }
          resolutions.push(...(((r.data || {}).resolutions) || []))
        }
        // The same two asks as the 'checks' relay before the review (ORCH-685): the gate's
        // own schema first, then once more under the items schema where the answer passed
        // without its items.
        const relayName = `checks-l1-p${pass}`
        let g = await relay(relayName, UNIT, `vsdd gate spec${cyc} --wait 540 --json`, S_GATE, 'Review')
        if (g.ok && g.passed && !itemsOf(g)) g = await relay(relayName, UNIT, `vsdd gate spec${cyc} --wait 540 --json`, GATE_WITH_ITEMS, 'Review')
        if (!g.ok) {
          checkStopped = String(g.error || 'the cross-set check could not run')
          return { ok: false }
        }
        // The check after a fix round must pass; a failing one stops the loop, whatever
        // it named; a check that names nothing at all is no evidence either.
        if (!g.passed) {
          checkStopped = failuresOf(g) || M1
          return { ok: false }
        }
        const items = itemsOf(g)
        if (!items) {
          checkStopped = M1
          return { ok: false }
        }
        set = { sha: String(g.sha || ''), items } // a passing check replaces the set
        return { ok: true, resolutions }
      },
    })
    out.verdicts.push({
      loop: 'specification', outcome: v.outcome, reason: v.reason, passes: v.passes, rounds_used: v.rounds_used,
      open: v.blocking.length, uncovered: v.coverage_missing.length,
    })
    if (fixerStopped) return end('blocked', fixerStopped)
    if (checkStopped) return end('blocked', checkStopped)
    // A specification loop stopped at its cap goes on to the scenario loop: the run's ends
    // are read after both loops. Any other non-converged outcome ends here.
    if (v.outcome !== 'converged' && !(v.outcome === 'blocked' && v.reason === 'cap')) {
      return end(v.outcome === 'failed' ? 'failed' : 'blocked', `The specification review did not converge (${v.reason}).`)
    }
    if (v.outcome === 'converged') { specAdvice = v.advisory; specConverged = true; advice = advisoryWords(specAdvice, Array.isArray(s.waived) ? s.waived : []) } // ORCH-2298

    // The scenario loop, run second (D6): its entry is the scenarios-check step's, read
    // three ways; nothing of it is adopted silently.
    phase('Review')
    if (!scenariosEntry) {
      const r = await step('product-owner', 'scenarios-check', 'scenarios',
        `${Q} The change analysis is at ${DR}. ${W('Run the closing command; fix what it names.', ['product'])}`,
        { phase: 'Review', method: 'holdout-scenarios', closing: gatePart('scenarios') })
      if (r.status !== 'done') return end(r.status === 'failed' ? 'failed' : 'blocked', r.summary)
      const specEntries = (r.gates || []).filter((g) => g.gate === 'spec')
      const last = specEntries[specEntries.length - 1]
      const items = last && (((last.metrics || {}).items || {}).scenarios)
      if (last && last.passed && last.sha === r.head && Array.isArray(items)) {
        scenariosEntry = last // the loop runs on the step's own passing entry (D6)
      } else if (last && !last.passed && (last.metrics || {}).files === 0) {
        // Only an entry that names no scenario file skips the loop (D6, by the gate's
        // own count); no entry at all is R10, never a skip (WR-wf-feature-4).
        log('scenarios-check found no scenario file to review; the scenario loop is skipped.')
      } else {
        return end('blocked', last ? (failuresOf(last) || M1) : 'scenarios-check returned no usable spec gate entry.') // R10, its failures
      }
    }
    if (scenariosEntry) {
      const scenRaw = ((scenariosEntry.metrics || {}).items || {}).scenarios
      const scen = { sha: String(scenariosEntry.sha || ''), items: normItems(scenRaw) }
      // The scenario loop counts its own rounds used (ORCH-735): the one value both the
      // loop's used count and the fix round's "last" test read (C1-4).
      const scenUsed = frame && typeof frame.scenario_rounds_used === 'number' ? frame.scenario_rounds_used : 0
      const sv = await converge({
        perimeter: 'spec', subject: 'scenarios', cap: RUN.limits.passes,
        used: scenUsed,
        waived: Array.isArray(s.waived) ? s.waived : [], holder: true,
        review: async (pass, claims, gaps) => {
          const r = await step('scenario-reviewer', `review-scenarios-l1-p${pass}`, 'scenarios',
            W(`Review the hidden scenarios under .factory/holdout against the product specifications under .factory/specs/product. `
              + `${HOLDOUT} Review items: ${scen.items.join(', ') || 'nothing'}. The commit under review: ${scen.sha}. `
              + `Claims to verify from the last pass: ${JSON.stringify(claims)}. Not yet covered: ${gaps.join(', ') || 'nothing'}.`, ['product'], false),
            { phase: 'Review', method: 'review-scenarios', data: S_REVIEW_DATA, loop: 1, pass })
          if (r && r.status === 'blocked') return { ok: false, blocked: true }
          if (!r || r.status !== 'done' || ((r.data || {}).reviewed_sha) !== scen.sha) return { ok: false }
          for (const f of (r.data || {}).findings || []) raisedBy.set(f.key, `review-scenarios-l1-p${pass}`)
          const rows = (r.data || {}).coverage || []
          return {
            ok: true, head: scen.sha,
            findings: (r.data || {}).findings || [],
            claim_checks: (r.data || {}).claim_checks || [],
            coverage_missing: scen.items.filter((item) => !rows.some((c) => c.item === item && (c.state === 'checked' || c.state === 'not_checkable'))),
          }
        },
        fix: async (open0, advisory, pass) => {
          const resolutions = []
          // The loop's last fix round, by the scenario loop's own count, hands no advisory
          // finding (ORCH-735).
          const lastRound = scenUsed + pass + 1 >= RUN.limits.passes
          const r = await gated('product-owner', `fix-scenarios-l1-p${pass}`, 'scenarios',
            `${Q} The change analysis is at ${DR}. ${W(`Fix each blocking finding, or dispute it with evidence: ${JSON.stringify(open0)}. Cheaper improvements: ${JSON.stringify(lastRound ? [] : advisory.slice(0, 10))}.`, ['product'])}`,
            'spec', { phase: 'Review', method: 'holdout-scenarios', closing: gatePart('scenarios'), data: S_FIX_DATA, loop: 1, pass })
          if (r.status !== 'done') {
            if (r.status === 'blocked') fixerStopped = r.summary
            return { ok: false }
          }
          resolutions.push(...(((r.data || {}).resolutions) || []))
          const g = (r.gates || []).find((x) => x.gate === 'spec' && x.passed && x.sha === r.head)
          if (!g) return { ok: true, resolutions } // the gate entry stands as the closing evidence
          const printed = ((g.metrics || {}).items || {}).scenarios
          if (!Array.isArray(printed)) {
            checkStopped = M1 // an entry that measured nothing would review nothing
            return { ok: false }
          }
          scen.sha = String(g.sha || '')
          scen.items = normItems(printed) // the passing entry replaces the set, items included
          return { ok: true, resolutions }
        },
      })
      out.verdicts.push({
        loop: 'scenarios', outcome: sv.outcome, reason: sv.reason, passes: sv.passes, rounds_used: sv.rounds_used,
        open: sv.blocking.length, uncovered: sv.coverage_missing.length,
      })
      if (fixerStopped) return end('blocked', fixerStopped)
      if (checkStopped) return end('blocked', checkStopped)
      // A scenario loop stopped at its cap closes the run as the checkpoint reads it; any
      // other non-converged outcome ends the run in the script's own words (R10).
      if (sv.outcome !== 'converged' && !(sv.outcome === 'blocked' && sv.reason === 'cap')) {
        return end(sv.outcome === 'failed' ? 'failed' : 'blocked', `The scenario review did not converge (${sv.reason}).`)
      }
      // ORCH-2298: the clause is worded where every loop the run ran converged; a loop stopped at
      // its cap holds a blocking finding open, and its close is the base's sentence byte for byte.
      advice = specConverged && sv.outcome === 'converged' ? advisoryWords(specAdvice.concat(sv.advisory), Array.isArray(s.waived) ? s.waived : []) : ''
    }
  }

  return end('done', amendMark
    ? `The amended specification is reviewed${advice}; the checkpoint opens the decision.`
    : `The specification is evolved and reviewed${advice}; the checkpoint opens the decision.`)

} catch (e) {
  return end('failed', `The script stopped on an error: ${String(e && e.message || e).slice(0, 300)}`)
}