export const meta = {
  name: 'verify',
  description: 'Verify a cycle for release: deliver the open fix stories, run rounds of the release gate beside the adversarial, security and UI reviews and the hidden scenarios, converge with fix stories and arbitration, and close',
  whenToUse: 'Run as the release gate of a cycle whose wave is closed: /vsdd-factory:verify, with only=<checks> to measure named checks without a review, or cycle=<id> for one cycle.',
  phases: [
    { title: 'Survey' }, { title: 'Stories' }, { title: 'Gate' },
    { title: 'Review' }, { title: 'Fix' }, { title: 'Close' },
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
// <<< stamped:prelude

// The verify workflow (SP/workflows/verify.md): the cycle's open fix stories first, then rounds of
// the release gate -- baseline and measured checks beside the reviews that only read, the UI review
// and the hidden scenarios when the measured job has returned -- converged with fix stories and
// arbitration, and the close. Every step's subject is "" (D1): the run is the cycle's.

RUN.wf = 'verify'
const a = parseArgs(args, 'rest', ['only', 'cycle', 'repo'])

// The loop the run verifies (ORCH-1364): 1 for a first verification -- every step's name and
// identity below carries it, and the number the survey named when a verification after a close
// runs as a loop of its own, with rounds of its own under the same cap.
let LOOP = 1

const out = { status: '', summary: '', progress: false, decisions: [], next: { kind: '' } }
let VERDICT = null
let CHILD = 0 // what the runStories() calls charged on top of the run's own agents (RX P2)
const COUNTS = () => ({ agents: RUN.agents - CHILD, spikes: RUN.spikes })
const result = () => ({
  workflow: 'verify', subject: '', status: out.status, summary: out.summary,
  progress: out.progress, decisions: out.decisions, next: out.next,
  counts: COUNTS(), agents: RUN.agents - CHILD, spent: RUN.agents,
  verdicts: VERDICT === null ? [] : [VERDICT],
})

// ----------------------------------------------------------------- arguments (3.1)
// An argument that is given and not usable ends the run failed with no step and no clerk call
// (RX P2); a word outside the named arguments is unread and refused the same way.
const wrong = []
const ARG_NAMES = ['only', 'cycle', 'repo']
// The runner's context keys ride the argument object beside the person's words (CATCHUP-R6);
// any other key no argument of this workflow names is refused.
const CONTEXT_NAMES = ['project_dir', 'plugin_root', 'run_id']
for (const key of Object.keys(a)) {
  if (!ARG_NAMES.includes(key) && !CONTEXT_NAMES.includes(key) && key !== 'rest') {
    wrong.push(`"${String(key).slice(0, 30)}" is not an argument of this workflow`)
  }
}
if (typeof args === 'string') {
  for (const name of ARG_NAMES) {
    if (args.split(/\s+/).filter((w) => w.startsWith(`${name}=`)).length > 1) {
      wrong.push(`${name}= is named twice; the last would win, so the words are refused`)
    }
  }
}
if (a.rest) wrong.push(`"${String(a.rest).slice(0, 60)}" is not an argument of this workflow`)
if (a.cycle !== undefined && !safe(a.cycle)) wrong.push(`cycle="${String(a.cycle).slice(0, 40)}" is not a cycle id: letters, digits, dot, slash, underscore and hyphen, a letter or digit first`)
if (a.repo !== undefined && !safe(a.repo)) wrong.push(`repo="${String(a.repo).slice(0, 40)}" is not a repository name`)
const ONLY = []
if (a.only !== undefined) {
  const words = Array.isArray(a.only) ? a.only : String(a.only).split(',')
  for (const w of words) {
    const name = String(w === null || w === undefined ? '' : w).trim()
    if (!safe(name)) wrong.push(`only=${String(a.only).slice(0, 40)}: "${name.slice(0, 20)}" is not a check of the release gate`)
    else if (ONLY.includes(name)) wrong.push(`only=${String(a.only).slice(0, 40)}: "${name}" is named twice`)
    else ONLY.push(name)
  }
  if (ONLY.length < 1 || ONLY.length > 8) wrong.push(`only=${String(a.only).slice(0, 40)}: name one to eight checks`)
}
if (wrong.length) {
  out.status = 'failed'
  out.summary = `verify reads only=<checks>, cycle=<id> and repo=<name>: ${wrong.join('; ')}.`
  return result()
}

// ----------------------------------------------------------------- the survey and the close
const CYCLE = a.cycle === undefined ? '' : safe(a.cycle)
let CONFIG = null
// ORCH-117: one classification of the close's answer. An answer with a status (or ok true) is
// the checkpoint's word; a missing tool is its own class with its remedy; SILENCE is ok false
// with no status and an error that is empty or the stamped relay's own lost-answer sentence
// (RELAY_LOST, tied to the prelude by tests/lint/test_verify_workflow.py); A REFUSAL is ok false
// with no status and any other error -- an answer, never silence. Only a silent close is asked
// once more (D3); a refusal ends the exchange, and its reason is kept whole.
const RELAY_LOST = 'The clerk step returned nothing, twice.'
const REFUSED_DONE = 'Verify converged in this run, but the checkpoint refused the close: it is not closed.'
const closeClass = (c) => {
  if (c.status || c.ok) return 'answer'
  if (notOnPath(c)) return 'not_on_path'
  const err = String(c.error || '')
  return err === '' || err === RELAY_LOST ? 'silent' : 'refused'
}
// One composer for a summary that must carry a word whole after it (ORCH-117): a word that is
// itself over 600 characters is cut at 600, at its end; else the word alone when there is no
// summary or no room for one; else the summary's first 600 - word.length - 1 characters,
// trimmed at its end, a space, the word.
const fitSummary = (summary, word) => {
  const tail = word.length > 600 ? word.slice(0, 600) : word
  const room = 600 - tail.length - 1
  const head = summary && room > 0 ? String(summary).slice(0, room).replace(/\s+$/, '') : ''
  return head ? `${head} ${tail}` : tail
}

const end = async (word, why) => {
  out.status = word
  out.summary = String(why || '').slice(0, 600)
  phase('Close')
  const cmd = `vsdd checkpoint verify --run ${RUN.id}${word === 'failed' ? ' --outcome failed' : ''} --json`
  let c = await relay('close', '', cmd, S_CLOSE, 'Close')
  let cls = closeClass(c)
  if (cls === 'silent' || cls === 'not_on_path') { // a close that answered nothing is asked once more (D3)
    c = await relay('close-2', '', cmd, S_CLOSE, 'Close')
    cls = closeClass(c)
    if (cls === 'silent' || cls === 'not_on_path') {
      out.status = 'failed'
      // 'Did not answer' is said only of silence twice; a lost tool keeps its own remedy (ORCH-117).
      out.summary = cls === 'not_on_path' ? NOT_ON_PATH_SUMMARY
        : `The checkpoint did not answer for run ${RUN.id}; the run lock may still be held.`
      return result()
    }
  }
  if (cls === 'refused') { // a refusal is an answer: failed, the checkpoint's reason kept whole (ORCH-117)
    out.status = 'failed'
    out.progress = false
    out.decisions = []
    out.next = c.next ? c.next : ((s && s.next) ? s.next : { kind: '' })
    out.summary = fitSummary(String(why || ''),
      word === 'done' ? `${REFUSED_DONE} ${String(c.error || '')}` : String(c.error || ''))
    return result()
  }
  out.status = c.status
  out.progress = c.progress
  out.decisions = c.decisions
  out.next = c.next || { kind: '' }
  // M2: the run converged, but the checkpoint's word is neither done nor needs_human -- said, not
  // silenced behind the converged summary.
  if (word === 'done' && c.status !== 'done' && c.status !== 'needs_human') {
    out.summary = `Verify converged in this run, but the checkpoint answered "${c.status}": it is not closed.`
  }
  out.summary = withStoppedWords(out.status, out.summary, out.next) // ORCH-765: the next step named, the records unread
  return result()
}

const askSurvey = () => relay('survey', '',
  `vsdd survey verify${CYCLE ? ` --cycle ${CYCLE}` : ''}${a.repo !== undefined ? ` --repo ${safe(a.repo)}` : ''} --wait 540 --json`,
  S_SURVEY, 'Survey')
phase('Survey')
let s = await askSurvey()
if (!s.workflow && !notOnPath(s)) s = await askSurvey()

const unmet = s.ok ? (s.preconditions || []).filter((p) => !p.met) : []
if (notOnPath(s)) {
  out.status = 'blocked'
  out.summary = NOT_ON_PATH_SUMMARY
  out.next = s.next || { kind: '' }
  return result()
}
if ((!s.ok || unmet.length) && !s.run_id) {
  out.status = 'blocked'
  out.summary = String(s.error || unmet.map((p) => `${p.name}: ${p.detail}`).join('; ')).slice(0, 600)
  out.next = s.next || { kind: '' }
  return result()
}

try {
  RUN.id = s.run_id; RUN.dir = s.project_dir; RUN.root = s.plugin_root
  if (!s.ok || unmet.length) {
    return await end('failed', s.error || unmet.map((p) => `${p.name}: ${p.detail}`).join('; '))
  }
  CONFIG = s.config || {}
  const override = CONFIG.tier_override
  if (override !== null && (typeof override !== 'object' || typeof override.model !== 'string' || typeof override.effort !== 'string')) {
    return await end('blocked', 'The survey answered no usable tier_override; config.tier_override is neither an object with model and effort nor null.')
  }
  RUN.tier = CONFIG.tier_override || null
  applyLimits(s.limits) // an unknown key fails the run, loudly, through the close
  // ORCH-1364: the loop and the verified-at answer ride config.frame, the object the survey's
  // schema names for the workflow's own values -- the relay keeps every key of it, where an
  // answer's top key the schema does not name is dropped before the script sees the answer.
  const FRAME_VALUES = CONFIG.frame && typeof CONFIG.frame === 'object' ? CONFIG.frame : {}
  LOOP = Math.max(1, Number(FRAME_VALUES.loop) || 1)
  // A run on a unit whose judged loop itself closed verified at the target's commit does no
  // work and writes nothing: the survey's answer is the run's sentence: the cycle is verified
  // at that commit, and what waits (the open decisions alone) waits on the person.
  if (FRAME_VALUES.verified_at) {
    const waiting = Array.isArray(FRAME_VALUES.waits) ? FRAME_VALUES.waits : []
    const waits = waiting.length
      ? `; ${waiting.join(', ')} wait${waiting.length === 1 ? 's' : ''}`
      : ''
    return await end('done', `The cycle is verified at ${String(FRAME_VALUES.verified_at).slice(0, 12)}${waits}.`)
  }

  // The frame (3.4): the required checks and the first-release boolean. Either missing or of
  // another shape leaves the answer unread: nothing is started (M3).
  const frame = CONFIG.frame
  const required = frame && typeof frame === 'object' && Array.isArray(frame.required) ? frame.required : null
  const firstRelease = frame && typeof frame === 'object' ? frame.first_release : undefined
  if (required === null || typeof firstRelease !== 'boolean') {
    return await end('failed', 'The survey\'s answer is unusable: config.frame carries no required list and no first_release boolean.')
  }
  const scope = firstRelease ? 'full' : 'delta'
  const due = required.includes('adversarial')
  const REVISE = CONFIG.revise && typeof CONFIG.revise === 'object' ? CONFIG.revise : {}
  const note = typeof REVISE.note === 'string' ? REVISE.note : ''
  const direct = note !== ''

  const W = `Verify of cycle ${s.cycle}; scope: ${scope}.` + (note ? ` The person's direction: ${note.replace(/[.\s]+$/, '')}.` : '')
  const E = safe(s.cycle)
  // The one line every step that runs the product carries (the round fix-env-head): the subject is
  // E, the head is the commit the round's baseline measured, through safe().
  const startLine = (sha) =>
    `Start the product with: vsdd -C ${shellWord(RUN.dir)} env start --subject ${E} --head ${safe(sha)} --json, the method's start command with the commit to run, as the whole command of its own Bash call with a Bash timeout of 600000.`
  const GATE = (only) => `vsdd gate release${only ? ` --only ${only}` : ''} --run ${RUN.id} --wait 540 --json`
  // Both gate relays hand the clerk the plain S_GATE (r2-C1-1): every refusal of `vsdd gate
  // release` prints no metrics, so a schema that required them would bury the gate's own error
  // under a relay loss -- an ok-false answer goes to the reader as it stands. The reader's own
  // conditions hold on a yes answer only (ORCH-552): one that names the release gate and its
  // commit is asked for once more through the relay's one retry when the relay lost a key a
  // reader refuses for -- metrics.required (the one reader), findings on a failed answer (the
  // failed baseline's as the failed measured round's), metrics.needs and
  // metrics.holdout_batches (the measured answer's, each read against the baseline's). Lost
  // twice, the answer comes back refused with the lost key named, which the reader reads as
  // any refusal. An answer that fails the reader on other grounds -- no gate named, no
  // commit -- is the clerk's invention or the tool's worst day: the reader's own verdict on
  // it stands, and no key is asked for.
  const askGate = async (name, only) => {
    // The first key a reader of a yes answer refuses for and the relay lost (ORCH-552), in
    // the order the readers refuse them. findings is asked for on a failed answer only, and
    // one that is present but empty is the reader's own word (no finding to answer), not a
    // loss. needs and holdout_batches stand on every answer the tool prints; a lost one
    // silently skips the reviews the tool asked for or draws the wrong holdout.
    const lost = (x) => {
      if (!x || !x.ok || x.gate !== 'release' || !safe(x.sha)) return ''
      if (!Array.isArray(x.metrics && x.metrics.required)) return 'metrics.required'
      if (x.passed !== true && !Array.isArray(x.findings)) return 'findings'
      if (!(x.metrics && x.metrics.needs && typeof x.metrics.needs === 'object')) return 'metrics.needs'
      if (!Array.isArray(x.metrics && x.metrics.holdout_batches)) return 'metrics.holdout_batches'
      return ''
    }
    let g = await relay(name, '', GATE(only), S_GATE, 'Gate')
    let lk = lost(g)
    if (lk) {
      g = await relay(`${name}-lost`, '', GATE(only), S_GATE, 'Gate')
      lk = lost(g)
      if (lk) {
        g = { ...emptyOf(S_GATE), ok: false, error: `The clerk's relay lost ${lk}.` }
      }
    }
    return g
  }

  // ------------------------------------------------------------ the one gate-answer reader
  // The refusal an unusable answer gets (3.4): blocked for a lost tool, a refused call or a hub's
  // joined answer; failed for an answer of the wrong shape. Null when the answer is readable.
  const M4 = (why) => `The release gate's answer is unusable: ${why}.`
  const usable = (g) => {
    if (notOnPath(g)) return { word: 'blocked', why: NOT_ON_PATH_SUMMARY }
    if (!g.ok) return { word: 'blocked', why: String(g.error || 'the release gate refused the call') }
    if (g.metrics && g.metrics.repos !== undefined) {
      return { word: 'blocked', why: 'The release gate answered for a hub: verify there is not built.' }
    }
    if (g.gate !== 'release') return { word: 'failed', why: M4('the answer names no release gate') }
    if (!safe(g.sha)) return { word: 'failed', why: M4('the answer carries no commit the run can measure at') }
    if (!Array.isArray(g.metrics && g.metrics.required)) return { word: 'failed', why: M4('metrics.required is no array') }
    return null
  }
  let lastSha = ''
  let stopped = null
  const stop = (word, why) => { stopped = { word, why }; return { ok: false } }
  const raised = new Set() // keys a failed round or holdoutFindings raised in this loop (D9)
  const shownFindings = new Map() // every finding a pass of this loop returned, by key
  // The measurement is the confirmation of a claim on a finding a failed round or the holdout
  // raised in this loop (D9): resolved when this round does not raise the key again, and
  // not_resolved when it does. A reviewer's finding is left to the reviewers' own claim checks;
  // the reviewers' entries come after the measured ones, so their word on a key holds.
  const finishRound = (head, findings, checks, claims, covs = [], hand = [], handMore = 0) => {
    for (const f of findings) shownFindings.set(String(f.key), f)
    const held = new Set(findings.map((f) => String(f.key)))
    // (ORCH-1545 R2): a claim check `resolved` for a claim that carries no commit - the `open`
    // resolution a fix round hands back for a key nothing was delivered for, a story's undelivered
    // key as much as a key no fix story was written for - is not taken as resolved, whoever's
    // word rides it. The measured check keeps its not_resolved, and a reviewer's own `resolved`
    // is dropped, not flipped: the measured answer stands first, and no later entry overrides it.
    // A key whose claim carries a commit resolves by measurement (D9) as before, and the
    // whole-sample holdout claims (convergence.md's holdout:<subject>:mean and :spread) resolve
    // by their measurement alone: no story carries them, their claims ride no commit, and the
    // D9 check answers them as it measures.
    const commitless = new Set(claims.filter((c) => !c.commit).map((c) => String(c.key)))
    // (ORCH-1545 r2 T1): the whole-sample spare holds only where no fix story of the round
    // carries the key; a key a story carries, whatever its name, follows R1 and R2 -- its
    // measured `resolved` is not taken while the story stands undelivered.
    const denied = (c) => commitless.has(String(c.key))
      && !(WHOLE_SAMPLE.test(String(c.key)) && !notDeliveredKeys.has(String(c.key)))
      && c.outcome === 'resolved' ? { ...c, outcome: 'not_resolved' } : c
    const dropResolved = (c) => (commitless.has(String(c.key)) && c.outcome === 'resolved') ? null : c
    const measuredChecks = claims
      .filter((c) => raised.has(String(c.key)))
      .map((c) => ({ key: c.key, outcome: held.has(String(c.key)) ? 'not_resolved' : 'resolved' }))
      .map(denied)
    // The hand commits in the release gate's range (RT P2, B6): the pass
    // keeps open every item no reviewer record of the pass marks checked,
    // and the overflow item when the range ran past the listing. The items
    // arrive already mapped ({item, patch}), by the baseline's or the
    // measured answer's metrics; no second mapping here, which would drop
    // them all (WR-team-delivery-11).
    const missing = hand.map((h) => h.item)
      .filter((item) => !covs.some((c) => c && c.item === item && c.state === 'checked'))
      .concat(Number(handMore) > 0 ? ['hand:more'] : [])
    return { ok: true, head, findings, claim_checks: measuredChecks.concat(checks.map(dropResolved).filter(Boolean)), coverage_missing: missing }
  }

  // ------------------------------------------------------------ the flow (3.4)
  if (ONLY.length) {
    // D10: only measures. Each name is one relay in the order given; no child, review or fix.
    const words = []
    for (const name of ONLY) {
      const g = await relay(`only-${name}`, '', GATE(name), S_GATE, 'Gate')
      if (notOnPath(g)) { words.push(`${name}: ${NOT_ON_PATH_SUMMARY.slice(0, 80)}`); continue }
      if (!g.ok) words.push(`${name}: ${String(g.error || 'refused')}`)
      else if (g.passed) words.push(`${name}: passed`)
      else words.push(`${name}: failed${Array.isArray(g.failures) && g.failures.length ? `: ${g.failures[0]}` : ''}`)
    }
    return await end('partial', `Measured only: ${words.join('; ')}. No review ran.`)
  }

  // Stories: the cycle's open fix stories are delivered first (D8), in one runStories() call that
  // is the batch promise's first call (RX P7). A round starts only when every story is delivered
  // and no unit is left blocked.open.
  phase('Stories')
  const starts = (u) => u.position !== 'delivered' && !(u.blocked && u.blocked.open)
  const todo = (s.units || []).filter(starts)
  if (todo.length) {
    const own = RUN.agents
    const kids = await runStories(todo)
    CHILD += RUN.agents - own
    const badKids = kids.results.filter((r) => r.status !== 'done' || (r.blocked && r.blocked.open))
    if (kids.skipped.length || badKids.length) {
      const missed = kids.skipped.map((u) => u.id).concat(badKids.map((r) => r.subject))
      return await end('partial', `${todo.length - missed.length} of ${todo.length} open stories were delivered; not delivered: ${missed.join(', ')}.`)
    }
  }
  const leftBlocked = (s.units || []).filter((u) => u.blocked && u.blocked.open)
  if (leftBlocked.length) {
    return await end('partial', `${(s.units || []).length - leftBlocked.length} of ${(s.units || []).length} open stories were delivered; not delivered: ${leftBlocked.map((u) => u.id).join(', ')}.`)
  }

  // Rounds.
  // (ORCH-1545 R1): the fix stories of the last fix round that ended without their delivery.
  // The run's end names each (`not delivered: <id>`), as it does where no story is delivered;
  // the round's own stops clear it, for their messages name the stories already.
  const notDelivered = []
  const undeliveredTail = () => {
    const parts = []
    if (notDelivered.length) parts.push(`Not delivered: ${notDelivered.join(', ')}.`)
    if (storylessKeys.length) parts.push(`No fix story for: ${storylessKeys.join(', ')}.`)
    return parts.length ? ` ${parts.join(' ')}` : ''
  }
  // (ORCH-1545 R2): the open keys of those stories - the claims whose `resolved` the script
  // does not take, until the story delivers and the claim carries its commit.
  const notDeliveredKeys = new Set()
  // (ORCH-1545 R1): the open keys no fix story was written for (new-fix's "owner <x> builds no
  // story kind", an uncarried key, a finding that names no member); the run's end names them.
  const storylessKeys = []
  // (ORCH-1545 R4): the gate's open-story refusal, recognized by its sentence - the words are
  // the gate's own test's (test_co_final_product_299_round.py).
  const OPEN_STORY_REFUSAL = /admitted and neither delivered nor descoped/
  // (ORCH-1545 r2 T2): the refusal is this run's fix order only where every story it names
  // (`story <id>;`) stands in this run's own undelivered list; a refusal that names another
  // run's story stops the run, whole, as its end.
  const ownUndelivered = (why) => {
    const named = Array.from(String(why).matchAll(/(?:^|[:,;])\s*story ([^;,]+);/g))
      .map((m) => m[1].trim())
    return named.length > 0 && named.every((id) => notDelivered.includes(id))
  }
  // (ORCH-1545 R2, r2 T1): the whole-sample holdout claims (topics/convergence.md), which
  // resolve by their measurement alone where no fix story was written for them. The key's
  // category is read (`holdout:<subject>:mean`, `holdout:<subject>:spread`), not the last
  // word alone.
  const WHOLE_SAMPLE = /^holdout:.*:(mean|spread)$/
  const v = await converge({
    perimeter: 'release', subject: '', cap: RUN.limits.rounds, used: s.rounds_used || 0,
    waived: s.waived || [], holder: true, direct,
    review: async (k, claims) => {
    if (stopped) return { ok: false }
    // The baseline relay is held to the schema that requires what the one reader
    // reads (ORCH-552): a yes answer that lost a reader's key -- metrics.required, findings
    // on a failed answer, metrics.needs, metrics.holdout_batches -- is asked for once more,
    // the lost key named, and never reaches the reader; a refusal goes to the reader as it
    // stands (r2-C1-1).
    const b = await askGate(`baseline-r${k}`, 'baseline')
    let bad = usable(b)
    // (ORCH-1545 R4): the gate's open-story refusal, met at a round's baseline while this run
    // owes a fix round over the undelivered story, is no stop: the pass runs its fix round over
    // the open findings again (the story taken up where its unit is open), and the cap's stop
    // for a person stays the way out - the cap bounds the route, no endless round. The refusal
    // is the fix order only where every story it names is this run's own undelivered one.
    if (bad && !(OPEN_STORY_REFUSAL.test(String(bad.why)) && ownUndelivered(String(bad.why)))) {
      return stop(bad.word, bad.why)
    }
    if (bad) {
      const again = claims.map((c) => shownFindings.get(String(c.key))).filter(Boolean)
      if (!again.length) return stop(bad.word, bad.why)
      return { ok: true, head: lastSha, findings: again, claim_checks: [], coverage_missing: [] }
    }
    if (k > 1 && b.sha === lastSha) {
      return stop('partial', `The head is still ${String(b.sha).slice(0, 12)} after the fix round of round ${k - 1}.`)
    }
    if (!b.passed) {
      // A failed round gives the pass the round's findings, and its keys are raised from
      // measurement, exactly as the tool's rebuild reads the round it stored. A failed round
      // that names no finding answers no pass and fixes nothing: the answer is unusable (M4).
      const got = b.findings || []
      if (!got.length) return stop('failed', M4('a failed round named no finding for the pass to answer'))
      for (const f of got) { raised.add(String(f.key)); shownFindings.set(String(f.key), f) }
      lastSha = b.sha
      return { ok: true, head: b.sha, findings: got, claim_checks: [], coverage_missing: [] }
    }
    lastSha = b.sha
    const metrics = b.metrics || {}
    const more = (metrics.required || []).some((x) => x !== 'baseline')
    const needs = metrics.needs && typeof metrics.needs === 'object' ? metrics.needs : {}
    const batches = Array.isArray(metrics.holdout_batches) ? metrics.holdout_batches : []
    if (due && !E) {
      return stop('failed', 'The survey\'s answer is unusable: with a review due the cycle id is empty, and the product steps have no subject.')
    }
    if (due && scope === 'delta' && !b.diff_patch) {
      return stop('blocked', `The release gate named no diff patch for ${String(b.sha).slice(0, 12)}: the delta cannot be reviewed without it.`)
    }
    const T = `Tree root: ${RUN.dir}/.worktrees/_integration. Commit reviewed: ${b.sha}.`
    const where = scope === 'full'
      ? 'Scope: the whole system.'
      : `Scope: the delta. Diff patch: ${b.diff_patch} (range ${metrics.base || ''}...${b.sha}).`
    const claimsShown = claims.map((c) => {
      const f = shownFindings.get(c.key)
      return f && walled(f) ? { key: c.key, resolution: c.resolution, commit: c.commit } : c
    })
    const claimsLine = `Claims to verify from the last pass: ${JSON.stringify(claimsShown)}.`
    // The hand commits the measured answer lists (RT P2, B6): each an item
    // with its patch, accounted for by the adversary like the tool's items.
    const hand = (metrics.hand_commits || [])
      .filter((e) => e && e.commit)
      .map((e) => ({ item: 'hand:' + String(e.commit).slice(0, 12), patch: e.patch || '' }))
    const handLine = hand.length
      ? `Hand commits to account for, each an item with its patch: ${hand.map((h) => `${h.item} at ${h.patch}`).join(', ')}.`
      : ''
    // The one table of the review methods' inputs (WR-wf-verify-C1-2): for each method, one row
    // a sentence of the step's task, every input the method's `## Inputs` names stated or named
    // none -- a required input that is missing means blocked, not a substitute. Each task below
    // is joined from its method's rows; the node test holds every dispatched review prompt to
    // its method's rows (v-table) and the lint test holds each row to the method's
    // `## Inputs` line (tests/lint/test_verify_workflow.py). The arbiter's inputs (the open
    // findings with their keys, the dispute notes, the tree root) are stated in its task below.
    const rulesLine = `Review rules: ${CONFIG.review_rules || 'none'}.`
    const INPUT_ROWS = {
      'review-system': [T, where, `Architecture: ${RUN.dir}/.factory/specs/architecture.`, 'Contracts: none.', 'Properties: none.', rulesLine, ...(hand.length ? [`Account for each of: ${hand.map((h) => h.item).join(', ')}.`] : ['Account for each of: nothing.']), handLine, claimsLine],
      // WR-wf-verify-C1-2 (a): the security method's Inputs name the diff patch and the commit
      // range and its Finish binds reviewed_sha to the range's second commit; in full scope
      // there is no delta, so the row names both none and points at the commit above.
      'security-review': [T, scope === 'full' ? 'Scope: the whole system. Diff patch: none; commit range: none; the commit reviewed is the one named above.' : where, 'Story file: none.', 'Contract paths (bc_paths): none.', rulesLine, 'Account for each of: nothing.', `Scanner and test output: ${b.test_output || 'none'}; evidence: ${b.evidence || 'none'}.`, claimsLine],
      'ui-review': [T, `Lens: ui. Subject: ${E}. UX files: ${RUN.dir}/.factory/specs/ux. With evidence.final_demo set, review the final demo too; its findings name the owner demo-recorder.`, 'Account for each of: nothing.', startLine(b.sha), claimsLine],
      'holdout-eval': (ids) => [`Evaluate the hidden scenarios ${ids} against the running product.`, `Scenario directory: ${RUN.dir}/.factory/holdout.`, `Subject: ${E}.`, startLine(b.sha)],
    }
    const reviewStep = (lens, agent, method, task) =>
      step(agent, `review-${lens}-l${LOOP}-p${k}`, '', task,
        { phase: 'Review', method, data: S_REVIEW_DATA, loop: LOOP, pass: k })
    const reviewerOk = (r) => {
      if (r.status === 'blocked') return { blocked: true }
      if (r.status !== 'done' || (r.data && r.data.reviewed_sha) !== b.sha) return {}
      return { ok: true }
    }
    // The measured answer runs beside the reviews that only read (RX P9, D4).
    const lane = []
    if (more) lane.push(async () => ({ measured: await askGate(`measured-r${k}`, '') }))
    if (due) lane.push(async () => ({ adversary: await reviewStep('adversary', 'adversary', 'review-system', `${W} ${INPUT_ROWS['review-system'].filter(Boolean).join(' ')}`) }))
    if (due && needs.security === true) {
      lane.push(async () => ({ security: await reviewStep('security-reviewer', 'security-reviewer', 'security-review',
        `${W} ${INPUT_ROWS['security-review'].join(' ')}`) }))
    }
    let findings = []
    let checks = []
    let covs = []
    let blockedReviewer = false
    let measured = null
    for (const one of await parallel(lane)) {
      if (!one) return { ok: false }
      if (one.measured !== undefined) {
        const m = one.measured
        bad = usable(m)
        if (bad) return stop(bad.word, bad.why)
        if (m.sha !== b.sha) return stop('failed', M4('the measured answer measured another commit than the baseline named'))
        const mn = m.metrics && m.metrics.needs && typeof m.metrics.needs === 'object' ? m.metrics.needs : {}
        if ((mn.security === true) !== (needs.security === true) || (mn.ui === true) !== (needs.ui === true)) {
          return stop('failed', M4('the measured answer asks other reviews than the baseline named'))
        }
        const mb = Array.isArray(m.metrics && m.metrics.holdout_batches) ? m.metrics.holdout_batches : []
        if (mb.length !== batches.length) {
          return stop('failed', M4('the measured answer drew other holdout batches than the baseline named'))
        }
        if (!m.passed) {
          // A failed measured check drops the round's reviews, as the tool reads a failed round
          // (D5). Like the failed baseline above, one that names no finding answers no pass and
          // fixes nothing: the answer is unusable (M4), and no fix story is written over nothing.
          const got = m.findings || []
          if (!got.length) return stop('failed', M4('a failed measured round named no finding for the pass to answer'))
          for (const f of got) { raised.add(String(f.key)); shownFindings.set(String(f.key), f) }
          return { ok: true, head: m.sha, findings: got, claim_checks: [], coverage_missing: [] }
        }
        // The measured answer is the pass's one read of the range (RT P2, B6):
        // the hand items come from it when it ran, from the baseline else.
        measured = m.metrics && typeof m.metrics === 'object' ? m.metrics : {}
        continue
      }
      const entry = one.adversary !== undefined ? one.adversary : one.security
      if (!entry) return { ok: false }
      const ok = reviewerOk(entry)
      if (ok.blocked) { blockedReviewer = true; continue }
      if (!ok.ok) return { ok: false }
      findings = findings.concat((entry.data && entry.data.findings) || [])
      checks = checks.concat((entry.data && entry.data.claim_checks) || [])
      covs = covs.concat((entry.data && entry.data.coverage) || [])
    }
    if (blockedReviewer) return { ok: false, blocked: true }
    // The pass's coverage reads the measured answer's own metrics when it
    // ran (RT P2, B6: g, else b): never the baseline's alone.
    const src = measured || metrics
    const handFinal = (src.hand_commits || [])
      .filter((e) => e && e.commit)
      .map((e) => ({ item: 'hand:' + String(e.commit).slice(0, 12), patch: e.patch || '' }))
    if (!due) {
      return finishRound(b.sha, findings, checks, claims, covs, handFinal, src.hand_more)
    }
    // The UI review and the hidden scenarios run the product in the tree the measured job reset:
    // they start in a second parallel(), after measured-r<k> returned (D5, RX P9).
    const second = []
    if (needs.ui === true) {
      second.push(async () => ({ ui: await reviewStep('ui-reviewer', 'ui-reviewer', 'ui-review',
        `${W} ${INPUT_ROWS['ui-review'].join(' ')}`) }))
    }
    batches.forEach((batch, i) => {
      const n = i + 1
      const ids = batch && Array.isArray(batch.scenarios) ? batch.scenarios
        : batch && Array.isArray(batch.ids) ? batch.ids : batch
      const lens = `holdout-b${n}`
      second.push(async () => ({ holdout: await step('holdout-evaluator', `review-${lens}-l${LOOP}-p${k}`, '',
        INPUT_ROWS['holdout-eval'](JSON.stringify(ids === undefined ? [] : ids)).join(' '),
        { phase: 'Review', method: 'holdout-eval', data: S_HOLDOUT_DATA, loop: LOOP, pass: k }) }))
    })
    let scores = []
    let symptoms = []
    for (const one of await parallel(second)) {
      if (!one) return { ok: false }
      if (one.ui !== undefined) {
        const ok = reviewerOk(one.ui)
        if (ok.blocked) return { ok: false, blocked: true }
        if (!ok.ok) return { ok: false }
        findings = findings.concat((one.ui.data && one.ui.data.findings) || [])
        checks = checks.concat((one.ui.data && one.ui.data.claim_checks) || [])
        covs = covs.concat((one.ui.data && one.ui.data.coverage) || [])
        continue
      }
      const r = one.holdout
      if (!r) return { ok: false }
      if (r.status === 'blocked') return { ok: false, blocked: true }
      if (r.status !== 'done' || (r.head && r.head !== b.sha)) return { ok: false }
      scores = scores.concat((r.data && r.data.scores) || [])
      symptoms = symptoms.concat((r.data && r.data.symptoms) || [])
    }
    const holdout = metrics.holdout && typeof metrics.holdout === 'object' ? metrics.holdout : {}
    // The thresholds are named one by one from the survey's config.holdout (RX P4): a missing one
    // throws, loudly, and the run ends failed through the close.
    const holdoutFindingsHere = holdoutFindings('', scores, {
      mean_min: (s.config && s.config.holdout && s.config.holdout.mean_min),
      stddev_max: (s.config && s.config.holdout && s.config.holdout.stddev_max),
      must_pass_min: (s.config && s.config.holdout && s.config.holdout.must_pass_min),
      seed: holdout.seed, contracts: holdout.contracts, symptoms,
      scope: 'system',
    })
    findings = findings.concat(holdoutFindingsHere)
    for (const f of holdoutFindingsHere) raised.add(String(f.key))
    return finishRound(b.sha, findings, checks, claims, covs, handFinal, src.hand_more)
    },

  // ------------------------------------------------------------ the fix round (3.4)
    fix: async (open, advisory, k) => {
    if (stopped) return { ok: false }
    const nf = await relay(`new-fix-r${k}`, '', `vsdd story new-fix --verify --round ${k} --run ${RUN.id} --json`, S_SURVEY, 'Fix')
    if (notOnPath(nf)) return stop('blocked', NOT_ON_PATH_SUMMARY)
    if (!nf.ok) return stop('blocked', `Round ${k} left ${open.length} finding(s) open and no fix story was written for them: ${String(nf.error || 'no reason was given')}.`)
    const units = Array.isArray(nf.units) ? nf.units : []
    if (!units.length) return stop('blocked', `Round ${k} left ${open.length} finding(s) open and no fix story was written for them.`)
    const own = RUN.agents
    const kids = await runStories(units)
    CHILD += RUN.agents - own
    const badKids = kids.results.filter((r) => r.status !== 'done' || (r.blocked && r.blocked.open))
    if (kids.skipped.length) {
      notDelivered.splice(0, notDelivered.length)
      storylessKeys.splice(0, storylessKeys.length)
      return stop('partial', `A fix round did not fit in this run: ${kids.skipped.map((u) => u.id).join(', ')}.`)
    }
    if (badKids.length === kids.results.length) {
      notDelivered.splice(0, notDelivered.length)
      storylessKeys.splice(0, storylessKeys.length)
      // The round stops only when no fix story is delivered (the plan's 3.4: 'a round in which
      // no fix story is delivered ends the run partial'); the message names each such story.
      return stop('partial', `The head is still ${String(lastSha || '').slice(0, 12)} after the fix round of round ${k}: ` +
        `not delivered: ${badKids.map((r) => r.subject).join(', ')}.`)
    }
    const commitOf = new Map()
    const mergedOf = (r) => (r && r.status === 'done' && !(r.blocked && r.blocked.open)) ? (r.merged_sha || '') : ''
    notDelivered.splice(0, notDelivered.length)
    notDeliveredKeys.clear()
    storylessKeys.splice(0, storylessKeys.length)
    units.forEach((u, i) => {
      const sha = mergedOf(kids.results[i])
      if (!sha) {
        if (!notDelivered.includes(u.id)) notDelivered.push(u.id)
        for (const key of u.fixes || []) notDeliveredKeys.add(String(key))
        return
      }
      for (const key of u.fixes || []) if (!commitOf.has(key)) commitOf.set(key, sha)
    })
    for (const f of open) {
      if (!commitOf.has(f.key) && !notDeliveredKeys.has(String(f.key))
        && !WHOLE_SAMPLE.test(String(f.key))
        && !storylessKeys.includes(String(f.key))) storylessKeys.push(String(f.key))
    }
    // (ORCH-1545 R1): only the keys of a story that was delivered are claimed fixed, with the
    // commit that moved the head; a claim is made only with a commit. Every other open key, the
    // keys of a story that ended without its delivery and the keys no fix story was written for
    // included, is handed on as `open`, so the next pass judges it as open; the run's end names
    // the stories undelivered and the keys no story was written for.
    return {
      ok: true,
      resolutions: open.map((f) => commitOf.has(f.key)
        ? { key: f.key, resolution: 'fixed', commit: commitOf.get(f.key) }
        : { key: f.key, resolution: 'open', commit: '' }),
    }
    },

  // ------------------------------------------------------------ the arbiter (D6)
    arbitrate: async (open, k, notes) => {
    if (stopped) return null
    const shown = open.filter((f) => !walled(f))
    if (!shown.length) return null
    const withNotes = shown.map((f) => (notes && notes.has(f.key) ? { ...f, dispute_note: notes.get(f.key) || '' } : f))
    const ta = `Tree root: ${RUN.dir}/.worktrees/_integration. Commit reviewed: ${lastSha || ''}.`
    const r = await step('architect', `arbitrate-l${LOOP}`, '',
      `${W} ${ta} A reviewer and a builder still disagree after ${RUN.limits.rounds} passes. Rule on each finding: the findings follow with their keys, each with the builder's dispute note when the builder gave one: ${JSON.stringify(withNotes)}.`,
      { phase: 'Review', method: 'arbitrate', data: S_RULING_DATA, loop: LOOP, pass: k })
    if (r.status !== 'done') return null
    const keys = new Set(shown.map((f) => f.key))
    return { rulings: ((r.data && r.data.rulings) || []).filter((x) => keys.has(x.key)) }
    },

  })
  VERDICT = {
    loop: LOOP, outcome: v.outcome, reason: v.reason, passes: v.passes,
    rounds_used: v.rounds_used, head: v.head, coverage_missing: v.coverage_missing,
    blocking: (v.blocking || []).map((f) => String(f.key)),
  }
  // (ORCH-1545 R1): the run's end names each story the last fix round left undelivered.
  const tail = undeliveredTail()
  // (ORCH-1545 r2 T1, r2-C1-1): the tail joins behind a full stop where the stop sentence has
  // none, and where a tail is joined at all; an empty tail adds nothing.
  if (stopped) {
    const why = String(stopped.why || '')
    return await end(stopped.word, tail ? (/[.!?:]$/.test(why) ? `${why}${tail}` : `${why}.${tail}`) : why)
  }
  if (v.outcome === 'converged') {
    // The close's advisory words (ORCH-2298): the converged verdict names what was advisory.
    const advice = advisoryWords(v.advisory, s.waived || [])
    return await end('done', `Verify of ${s.cycle} converged at ${String(v.head || '').slice(0, 12)} after ${v.passes} round(s)${advice}.${tail}`)
  }
  if (v.reason === 'no_result') {
    return await end('failed', `Verify of ${s.cycle} did not converge (${v.reason}): ${v.blocking.length} finding(s) open.${tail}`)
  }
  return await end('needs_human', `Verify of ${s.cycle} did not converge (${v.reason}): ${v.blocking.length} finding(s) open.${tail}`)

} catch (e) {
  return await end('failed', `The script stopped on an error: ${String(e && e.message || e).slice(0, 300)}`)
}
