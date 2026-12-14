export const meta = {
  name: 'story',
  description: 'Deliver one story: failing tests, implementation, review to convergence, evidence, merge',
  whenToUse: 'Run for one story id. Normally started by the wave, feature, verify, maintain or multi workflows.',
  phases: [
    { title: 'Survey' }, { title: 'Tests' }, { title: 'Implement' },
    { title: 'Review' }, { title: 'Evidence' }, { title: 'Deliver' },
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

RUN.wf = 'story'
const a = parseArgs(args, 'story', ['repo'])
const sid = safe(a.story)
if (!sid) {
  return {
    workflow: 'story', subject: '', status: 'failed', summary: 'No valid story id was given.',
    passes: 0, advisory: 0, deferred: [], pr: '', merged_sha: '', verdicts: [],
    agents: RUN.agents, spikes: RUN.spikes, counts: { agents: RUN.agents, spikes: RUN.spikes },
  }
}

// A child (a.position set) runs no survey and no checkpoint; standalone the status is the
// checkpoint's (D1) and the result carries progress, decisions and next beside the schema's fields.
phase('Survey')
const child = Boolean(a.position)
const out = {
  workflow: 'story', subject: sid, status: '', summary: '',
  passes: 0, advisory: 0, deferred: [], pr: '', merged_sha: '', verdicts: [],
  agents: RUN.agents, spikes: RUN.spikes, counts: { agents: RUN.agents, spikes: RUN.spikes },
}
const COUNTS = () => ({ agents: RUN.agents, spikes: RUN.spikes })
let u, surveyNext = null, s = null
if (child) {
  u = a.position
  RUN.id = a.run_id; RUN.dir = a.project_dir; RUN.root = a.plugin_root
  RUN.tier = a.tier || null
} else {
  // The survey answers with its workflow name on any JSON it prints; empty means it printed
  // nothing or refused on usage, and a lost answer there strands the lock: ask once more (D3).
  const ask = () => relay('survey', sid, `vsdd survey story --subject ${sid}${a.repo ? ` --repo ${safe(a.repo)}` : ''} --wait 540 --json`, S_SURVEY, 'Survey')
  s = await ask()
  // A lost answer strands the lock, so it is asked once more (D3) — except when the tool itself
  // was missing: no call ran, no lock is held, and the run ends at once (E2RUN-3).
  if (!s.workflow && !notOnPath(s)) s = await ask()
}

// end(word, why) is the one way out once a run id is known: standalone it runs the checkpoint
// (D1), as a child it returns at once. The word shapes the close's --outcome and the summary only.
const ORDER = ['ready', 'red', 'green', 'reviewed', 'evidenced', 'delivered']
// A close that refuses is an answer, not silence (ORCH-115): its word is the error it printed,
// trimmed, when that is not empty and not the relay's own sentence and not the missing tool's.
const RELAY_LOST = 'The clerk step returned nothing, twice.'
const saidIn = (r) => {
  const t = String((r && r.error) || '').trim()
  return t && !notOnPath(r) && t !== RELAY_LOST ? t : ''
}
// The word rides whole after the summary: the summary is cut to fit, and only a word over 600
// characters is cut.
const fitSummary = (summary, word) => {
  const w = String(word || '')
  if (!w) return String(summary || '').slice(0, 600)
  const sum = String(summary || '').trim()
  const room = 600 - w.length - 1
  if (!sum || room < 1) return w.slice(0, 600)
  return sum.slice(0, room).trimEnd() + ' ' + w
}
// ORCH-1552: a step whose agent ended without a recorded result is named at the story's end —
// the step, the attempt that lost it and the refusal's sentence the record carries.
const stepLost = (r) => r.refused ? `${r.summary} (step ${r.step.name}, attempt ${r.step.attempt}: ${r.refused})` : r.summary
const end = async (word, why) => {
  out.status = word
  out.summary = String(why || '').slice(0, 600)
  out.agents = RUN.agents; out.spikes = RUN.spikes; out.counts = COUNTS()
  if (child) return out
  const cmd = `vsdd checkpoint story --run ${RUN.id}${word === 'failed' ? ' --outcome failed' : ''} --json`
  let c = await relay('close', sid, cmd, S_CLOSE, 'Deliver')
  const spoken = saidIn(c)
  if (!c.ok && !c.status) { // a close that printed nothing is asked once more (D3)
    c = await relay('close-2', sid, cmd, S_CLOSE, 'Deliver')
    if (!c.ok && !c.status) {
      // The checkpoint heard nothing twice: the lock may still be held, and the script says so.
      // A missing tool is named as such, with its remedy, not as a lost checkpoint (E2RUN-3).
      // A refusing close that said why is an answer, not silence: its word rides whole (ORCH-115).
      out.status = 'failed'
      const lost = saidIn(c) || spoken
      out.summary = notOnPath(c)
        ? NOT_ON_PATH_SUMMARY
        : lost
          ? fitSummary(out.summary, `The checkpoint did not close run ${RUN.id}; the run lock may still be held: ${lost}`)
          : `The checkpoint did not answer for run ${RUN.id}; the run lock may still be held.`
      return out
    }
  }
  // Standalone, the checkpoint's word is the run's (D1). The close may complain anyway: its
  // word, or the first answer's when the checkpoint took the run, rides after the summary
  // (ORCH-115). A close that then succeeded has nothing to explain.
  out.status = c.status // standalone, the checkpoint's word is the run's (D1)
  out.progress = c.progress
  out.decisions = c.decisions
  out.next = c.next || surveyNext
  const lastWord = saidIn(c) || spoken
  if ((!c.ok && saidIn(c)) || (spoken && c.status !== 'done')) {
    out.summary = fitSummary(out.summary, lastWord)
  }
  out.summary = withStoppedWords(out.status, out.summary, out.next) // ORCH-765: the next step named, the records unread
  return out
}

let head = '', patch = '', log = ''
try { // everything after a run id is known is inside try, so the checkpoint always runs (D5)

  if (child) {
    if (a.limits) applyLimits(a.limits)
    if (ORDER.indexOf(u.position) < 0) throw new Error(`The unit's position "${u.position}" is not one of ${ORDER.join(', ')}.`)
  } else {
    // The survey is classified before anything of it is adopted (D4): the run's fate does not
    // depend on the shape of a config the survey wrote only on success.
    const unmet = s.ok ? (s.preconditions || []).filter((p) => !p.met) : []
    if ((!s.ok || unmet.length) && !s.run_id) {
      // Nothing opened: the reason is the survey's, and no lock is held (the table's row 2).
      // A missing tool ends the run here with its own cause and remedy, and no builder (E2RUN-3).
      const why = notOnPath(s) ? NOT_ON_PATH_SUMMARY : String(s.error || unmet.map((p) => `${p.name}: ${p.detail}`).join('; '))
      return {
        ...out, status: 'blocked',
        summary: why.slice(0, 600),
        next: s.next,
        agents: RUN.agents, spikes: RUN.spikes, counts: COUNTS(),
      }
    }
    RUN.id = s.run_id; RUN.dir = s.project_dir; RUN.root = s.plugin_root
    if (!s.ok || unmet.length) {
      // A refusal that still holds a run id is not expected (D4): close the run as failed.
      return end('failed', s.error || unmet.map((p) => `${p.name}: ${p.detail}`).join('; '))
    }
    // The override is the survey's typed answer: survey.config holds tier_override, an object
    // with model and effort or null, and the harness refuses another shape before the script
    // reads it (WB-prelude-5). The tier is never defaulted silently (L2-catchup-fix-1's promise).
    RUN.tier = s.config.tier_override || null
    applyLimits(s.limits) // an unknown key fails the run, loudly, through the close (D5)
    // A standalone story is one unit: the parent would have capped it at story_agents already (D13).
    RUN.limits.agents = Math.min(RUN.limits.agents, RUN.limits.story_agents)
    if (!s.units.length) return end('failed', `The survey returned no unit for story ${sid}.`)
    u = s.units[0]
    surveyNext = s.next
  }
  // A run that starts at a position resumes the unit's own patch and test output (path 2).
  head = u.head
  patch = u.diff_patch || ''
  log = u.test_output || ''

  const before = (p) => ORDER.indexOf(u.position) < ORDER.indexOf(p)
  const gate = (x) => `gate ${x} --story ${sid} --run ${RUN.id}`
  // The dictated commands below take the prelude's shellWord (WR-story-rest-1): a word of the safe
  // set as it is, any other single-quoted, so the run directory survives the clerk's shell as one word.
  // Where every builder and reviewer works: the story, its worktree, file and contracts (an empty
  // bc_paths member derives to no project file and is skipped), the conventions, the unit's descope
  // lines, the person's word.
  const contracts = (u.bcs || []).map((bc, i) => ((u.bc_paths || [])[i] ? `${bc} at ${u.bc_paths[i]}` : '')).filter(Boolean)
  const where = [
    `Story ${sid}.`,
    `Work only in the worktree ${u.worktree}.`,
    `Story file: ${u.story_path}.`,
    `Contracts: ${contracts.length ? contracts.join(', ') : 'none'}.`,
    `Conventions: ${u.conventions || 'none'}.`,
    ...(Array.isArray(u.descope_notes) ? u.descope_notes : []),
    u.guidance ? `Direction from the person: ${u.guidance}.` : '',
  ].filter(Boolean).join(' ')
  // F-ITEMS: the flag items the unit names, renewed by every passing green entry. A flag item is
  // covered only when a review record of the pass marks it checked (RW S4); no item, no change.
  let flagItems = Array.isArray(u.review_items) ? u.review_items.slice() : []
  // The hand: items (RT P2): a hand item is hand:<12 hex>, the commits that reached the branch
  // outside the factory, given to the review beside the flag items.
  const isHand = (i) => /^hand:[0-9a-f]{12}$/.test(i)
  // The passing green entry, and only one that passed at the step's own head, moves the patch and
  // the test output (D8); a --since result must also name the files its range changed.
  const takeGreen = (r, since) => {
    const g = (r.gates || []).find((x) => x.gate === 'green' && x.passed && x.sha === r.head) || null
    if (g) {
      patch = g.diff_patch || patch
      log = g.test_output || log
      if (g.metrics && g.metrics.flags && Array.isArray(g.metrics.flags.review_items)) flagItems = g.metrics.flags.review_items.filter((i) => !isHand(i)).concat(flagItems.filter(isHand))
      if (since && !Array.isArray(g.changed_files)) {
        throw new Error(`The green gate result for ${r.step.name} carries no changed_files; a --since range needs the files it changed.`)
      }
    }
    return g
  }
  // The waiting merge's summary (3.3): the kind in parentheses, then the link, when the answer
  // carries them. In local mode the governed delivery names no link (D4).
  const waits = (d) => `Story ${sid} passed every gate and waits for a person's merge decision` +
    (d.needs_person ? ` (${d.needs_person})` : '') + (d.pr ? `: ${d.pr}` : '') + '.'
  // The frozen-test word of a repair (3.2): the builder reports the frozen tests that must
  // change, and the test-writer, the only agent that may, re-freezes.
  const frozen = ' The tests frozen at the red gate are read-only for you. If one must change (a conflict marker inside it, or the green gate says "frozen test changed"), resolve and stage what is yours, then stop: return status "blocked" and list each such test in data.test_defects.'

  // The run's first builder step announces uncommitted work, whatever its stage (3.4): tests,
  // implement, the first fix of the review, evidence or the delivery repair. The step that runs
  // consumes the announcement; a retry of the same step keeps its o, so it announces again.
  let dirtyLeft = Boolean(u.dirty)
  if (before('red') && u.tests_agent) {
    phase('Tests')
    const r = await gated(u.tests_agent, 'tests', sid,
      `${where} Write a failing test for every acceptance criterion, with the stubs the tests need to build, and commit them. ` +
        `Acceptance criteria: ${(u.acs || []).join(', ') || 'none'}.`,
      'red', { phase: 'Tests', method: u.tests_method, closing: gate('red'), dirty: dirtyLeft })
    dirtyLeft = false
    if (r.status !== 'done') return end(r.status === 'failed' ? 'failed' : 'blocked', stepLost(r))
    head = r.head
  }

  if (before('green')) {
    phase('Implement')
    const impl = (name, more) => gated(u.impl_agent, name, sid,
      `${where} ` + (u.red_gate
        ? 'Make the failing tests pass one at a time with the least code. The tests frozen at the red gate are read-only for you. ' +
          'If a frozen test is wrong, stop: return status "blocked" and list it in data.test_defects.'
        : 'Build what the story asks for.') + (more || ''),
      'green', {
        phase: 'Implement', method: u.impl_method, closing: gate('green'),
        dirty: dirtyLeft, data: S_IMPLEMENT_DATA,
      })
    let r = await impl('implement')
    dirtyLeft = false
    const defects = (r.data && r.data.test_defects) || []
    if (u.red_gate && r.status === 'blocked' && defects.length) {
      // Only the test-writer may change a frozen test. It corrects the wrong ones and re-freezes,
      // once; then the implement stage runs once more with the test-writer's word (path 4).
      const t = await gated('test-writer', 'test-defects', sid,
        `${where} The implementer reports these frozen tests as wrong: ${JSON.stringify(defects)}. ` +
          'Correct each one that is wrong; for each you leave unchanged, say why in your summary.',
        'red', { phase: 'Implement', method: 'test-fixes', closing: `${gate('red')} --refreeze` })
      if (t.status !== 'done') return end(t.status === 'failed' ? 'failed' : 'blocked', stepLost(t))
      r = await impl('implement-2', ` The test-writer answered your report of wrong tests: ${t.summary}`)
    }
    if (r.status !== 'done') return end(r.status === 'failed' ? 'failed' : 'blocked', stepLost(r))
    head = r.head
    takeGreen(r, false)
  }

  // The review task's parenthesis names what the story's implement agent may write, keyed on
  // the agent's write grants as py/vsdd/policy/walls.toml ships them (the mirror below is held
  // against those rows by story_owner_sentence.test.mjs and test_fix_story_owner_sentence.py).
  // One rule for every class: a class the row grants is named in the parenthesis, and a finding
  // whose fix is any other file routes to the agent that writes it, so a product source file
  // leaves the story on a docs story, on a harness story and on a chore at ci, and a source file
  // that already exists leaves a scaffold chore. A create-only grant at the story's method
  // (devops's source:create@repo-setup, tests:create@repo-setup and @toolchain) is named by the
  // wall's own words, a new source or test file or one this story created (rules/write_scopes.py,
  // the story's-own clause, both halves: the file it creates and the one it wrote).
  const IMPL_GRANTS = {
    'technical-writer': ['docs'],
    verifier: ['harness', 'tests'],
    devops: ['ci', 'repo-config', 'manifests', 'source:create@repo-setup', 'tests:create@repo-setup', 'source:create@toolchain', 'tests:create@toolchain', 'harness:create@toolchain'],
    implementer: ['source', 'manifests'],
  }
  const implGrants = IMPL_GRANTS[u.impl_agent] || []
  const GRANTED_WORD = { docs: 'documentation', ci: 'CI', 'repo-config': 'repository configuration' }
  const grantedClasses = implGrants.filter((g) => !g.includes(':')).map((g) => GRANTED_WORD[g] || g)
  const createdFiles = [...new Set(implGrants
    .filter((g) => g.endsWith(`:create@${u.impl_method}`))
    .map((g) => (g.split(':')[0] === 'tests' ? 'test' : g.split(':')[0])))]
  if (createdFiles.length) grantedClasses.push(`a new ${createdFiles.join(' or ')} file or one this story created`)
  const andWords = (ws) => (ws.length <= 1 ? ws.join('') : `${ws.slice(0, -1).join(', ')} and ${ws[ws.length - 1]}`)
  const outsideWords = grantedClasses.length
    ? `its walls row grants it ${andWords(grantedClasses)}`
    : 'its walls row grants it nothing'

  // One review loop: the full diff (loop 1), then one loop per delivery round over the new commits
  // only. Loop and pass ride in every step's name and identity ([[topic:verdicts]]).
  // The close's advisory words (ORCH-2298): every converged review's verdict of the run leaves
  // its advisory findings in one list, and a clean close says as before.
  let advice = '', advised = []
  const lenses = [['adversary', 'review-story-diff']]
    .concat(['critical', 'high'].includes(u.criticality) || u.security ? [['security-reviewer', 'security-review']] : [])
  // The delivery's conflict answer names the work the merge brought in in one clause of its
  // detail, behind these words — the same words py/vsdd/delivery/deliver.py holds (ORCH-645,
  // no schema key): the loop behind that repair reads the clause from the detail by them and
  // carries it in the sentence below. A loop whose answer named nothing is tasked as ever.
  const MERGE_BRINGS_IN = "the merge brings in work that is not this story's change"
  const broughtSentence = (broughtClause) => broughtClause
    ? ` The delivery's conflict answer said: ${broughtClause}. That work is other stories' delivered and reviewed work, brought in from the integration branch, and it is not under review here: a defect seen in it is a finding of scope "integration", never a blocking finding of this story, and no fixer changes it. A change this story's repair itself made in a file named there stays under review.`
    : ''
  const review = async (loop, from, cap, must, used, broughtClause) => {
    const items = must || []
    const brought = broughtSentence(broughtClause)
    let fixerStopped = null
    const v = await converge({
      perimeter: 'story', subject: sid, cap, used, waived: u.waived || [],
      // A person's direct gives the first loop exactly one more round, the arbiter skipped (RW P4).
      direct: loop === 1 && Boolean(u.guidance) && (u.blocked || {}).kind === 'finding',
      review: async (pass, claims, gaps) => {
        const rs = await parallel(lenses.map(([l, m]) => () => step(l, `review-${l}-l${loop}-p${pass}`, sid,
          `${where}${brought} Tree root: ${u.tree}. Review the diff patch ${patch} (range ${from}...${head}). Test output: ${log || u.test_output}. ` +
            `Review rules: ${u.review_rules || 'none'}. Account for each of: ${items.concat(flagItems).join(', ') || 'nothing'}. ` +
            `Name the owner of each finding${u.red_gate ? ' as your method directs' : `: ${u.impl_agent}; for a finding whose fix is a file that agent may not write (${outsideWords}), the agent that writes it, and the scope "integration"`}. ` +
            `Claims to verify from the last pass: ${JSON.stringify(claims)}. Not yet covered: ${gaps.join(', ') || 'nothing'}.`,
          { phase: 'Review', method: m, data: S_REVIEW_DATA, loop, pass })))
        if (rs.some((r) => r && r.status === 'blocked')) return { ok: false, blocked: true } // a reviewer refused
        if (rs.some((r) => !r || r.status !== 'done' || (r.data && r.data.reviewed_sha) !== head)) return { ok: false }
        // Coverage counts from review-story-diff alone (D7): the adversary's rows decide.
        const seen = (rs[0] && rs[0].data && rs[0].data.coverage) || []
        const covered = (item) => seen.some((c) => c.item === item && c.state !== 'skipped')
        return {
          ok: true, head,
          findings: rs.flatMap((r) => (r.data && r.data.findings) || []),
          claim_checks: rs.flatMap((r) => (r.data && r.data.claim_checks) || []),
          coverage_missing: items.filter((item) => !covered(item)).concat(flagItems.filter((item) => !rs.some((r) => ((r.data && r.data.coverage) || []).some((c) => c.item === item && c.state === 'checked')))),
        }
      },
      fix: async (open, advisory, pass) => {
        // Routed on the owner the review named (D6): the test-writer fixes its own findings only
        // when the kind has a red gate, and the kind's implement agent fixes the rest. The
        // test-writer goes first: only it may re-freeze, and a strengthened test may then fail on
        // the code, so the builder follows even with no finding of its own. A later loop stays on
        // its range: every green here closes with --since, the test-writer's command too (D8).
        const sinceCmd = loop > 1 ? ` --since ${safe(from)}` : ''
        const greenCmd = `vsdd -C ${shellWord(RUN.dir)} ${gate('green')}${sinceCmd} --wait 540 --json`
        const mineOf = (tw) => (u.red_gate ? open.filter((f) => (f.owner === 'test-writer') === tw) : tw ? [] : open.slice())
        const adviceOf = (tw) => (u.red_gate ? advisory.filter((f) => (f.owner === 'test-writer') === tw) : tw ? [] : advisory.slice()).slice(0, 10)
        const resolutions = []
        let strengthenedFail = false
        for (const who of u.red_gate ? ['test-writer', u.impl_agent] : [u.impl_agent]) {
          const tw = who === 'test-writer'
          const mine = mineOf(tw)
          if (!mine.length && (tw || !strengthenedFail)) continue
          const r = await gated(who, `fix-${who}-l${loop}-p${pass}`, sid,
            `${where}${brought} Fix each blocking finding, or dispute it with evidence: ${JSON.stringify(mine)}. ` +
              (!tw && strengthenedFail ? 'Tests the test-writer strengthened and re-froze now fail on this code: make them pass. ' : '') +
              `Fix these too where it is cheap: ${JSON.stringify(adviceOf(tw))}.` +
              (tw ? ` After the re-freeze below, also run: ${greenCmd}  with a Bash timeout of 600000. If it prints state "pending", run the same command again. And add its output to gates.` : ''),
            tw ? 'red' : 'green',
            {
              phase: 'Review', method: tw ? 'test-fixes' : 'fix-findings',
              closing: tw ? `${gate('red')} --refreeze` : `${gate('green')}${sinceCmd}`, data: S_FIX_DATA, loop, pass,
              dirty: dirtyLeft,
            })
          dirtyLeft = false
          if (r.status !== 'done') {
            // A fixer that stops opens a decision at the checkpoint: never close it as failed (D10).
            if (r.status === 'blocked') fixerStopped = r.summary
            return { ok: false }
          }
          head = r.head
          const g = takeGreen(r, loop > 1) // patch, log, and the --since files the range changed (D8)
          if (tw) strengthenedFail = !g // a re-freeze with no passing green: the strengthened tests fail
          resolutions.push(...(((r.data && r.data.resolutions) || [])))
        }
        return { ok: true, resolutions }
      },
      arbitrate: async (open, pass, notes) => {
        const disputes = open.map((f) => ({ key: f.key, disputed: notes.get(f.key) || '' }))
        const r = await step('architect', `arbitrate-l${loop}`, sid,
          `${where}${brought} A reviewer and a builder still disagree after ${cap} passes. Rule on each finding: ${JSON.stringify(open)} ` +
            `The builder disputed these, with its note: ${JSON.stringify(disputes)}`,
          { phase: 'Review', method: 'arbitrate', data: S_RULING_DATA, loop, pass })
        return r.status === 'done' ? r.data : null
      },
    })
    // The result names each loop's verdict (D19), one entry per loop the run ended, in order.
    out.verdicts.push({
      loop, outcome: v.outcome, reason: v.reason, passes: v.passes, rounds_used: v.rounds_used,
      head: v.head, coverage_missing: v.coverage_missing,
    })
    out.passes += v.passes
    out.advisory += v.advisory.length
    out.deferred = out.deferred.concat(v.deferred)
    if (fixerStopped) v.fixerStopped = fixerStopped
    return v
  }

  if (before('reviewed')) {
    phase('Review')
    const v = await review(1, u.base, RUN.limits.passes, u.acs || [], u.rounds_used || 0)
    if (v.fixerStopped) return end('blocked', v.fixerStopped)
    if (v.outcome !== 'converged') return end(v.outcome === 'failed' ? 'failed' : 'blocked', `Review did not converge (${v.reason}).`)
    advised.push(...v.advisory); advice = advisoryWords(advised, u.waived || []) // ORCH-2298, the run's list
  }

  // Only a story with user-visible criteria records a demo; the tool builds the table itself otherwise.
  const evidence = (n) => gated('demo-recorder', n === 1 ? 'evidence' : `evidence-${n}`, sid,
    `${where} Evidence directory: ${u.demo_dir}. Record the demo evidence for each user-visible acceptance criterion.`,
    'demo', { phase: 'Evidence', method: 'demo', closing: gate('demo'), dirty: dirtyLeft })
  if (before('evidenced') && u.demo_required) {
    phase('Evidence')
    const r = await evidence(1)
    dirtyLeft = false
    // The caller ends the run itself (D5): end() is returned, never awaited and judged after.
    if (r.status !== 'done') return end(r.status === 'failed' ? 'failed' : 'blocked', stepLost(r))
  }

  if (before('delivered')) {
    phase('Deliver')
    for (let round = 1; ; round++) {
      // One clerk covers the whole delivery, the CI wait included: the command re-attaches to its
      // job while it is pending, and the next run re-attaches after a lost run (path 12).
      const d = await relay(`deliver-${round}`, sid, `vsdd story deliver --story ${sid} --run ${RUN.id} --wait 540 --json`, S_DELIVERY, 'Deliver')
      if (d.pr) out.pr = d.pr // every answer that names a link hands it to the result (D5)
      if (d.state === 'merged') { out.pr = d.pr; out.merged_sha = d.merged_sha; break }
      if (d.state === 'awaiting_merge') return end('needs_human', waits(d))
      // queued (T-DELIVERY, D6): the host accepted the merge and will make
      // it itself. Nothing waits for a person and no decision opens; the
      // run ends partial and the next delivery adopts the merge (3.6).
      if (d.state === 'queued') {
        return end('partial', `Story ${sid}'s pull request merges by itself at the host: ${d.pr}. Run the story again to adopt the merge.`)
      }
      if (!d.ok) {
        // Refused, checkout dirty, or no state at all: no repair. A person's word names the kind.
        // After delivery-governed no answer is refused with needs_person (its 3.7); the wording
        // stays for the answers that still carry the key, and SR-4 retires it with close-out.
        return end('blocked', d.needs_person ? `Delivery needs a person (${d.needs_person}): ${d.error}` : d.error)
      }
      if (!['ci_failed', 'conflict', 'review_stale'].includes(d.state)) {
        return end('blocked', `Delivery stopped in state ${d.state}.`)
      }
      if (round >= RUN.limits.delivery_rounds) {
        return end('blocked', `Delivery did not merge within ${RUN.limits.delivery_rounds} rounds (state ${d.state}).`)
      }
      // A repair and the scoped loop it feeds need the commit the verdict covered; the guard is
      // loud, through the catch, where a safe() test would smuggle an option (5.1).
      if (!safe(d.reviewed_sha)) throw new Error(`Delivery answered ${d.state} with no usable reviewed_sha.`)
      // The delivery names the hand: items its answer brought (RT P2): the scoped loop reviews
      // them with the flag items, and a hand item is covered only when it is marked checked.
      if (Array.isArray(d.hand_items)) flagItems = flagItems.filter((i) => !isHand(i)).concat(d.hand_items.filter(isHand))
      let must = []
      let repaired = false
      if (d.state !== 'review_stale') {
        // The repair, its frozen-test report and its second run (paths 4 and 8). The data is
        // S_IMPLEMENT_DATA for every kind: each implement method's Result names test_defects (D3).
        const repair = (name, more) => gated(u.impl_agent, name, sid,
          `${where} Delivery failed (${d.state}): ${d.detail} Repair it.` + (u.red_gate ? frozen : '') + (more || ''), 'green',
          { phase: 'Deliver', method: 'fix-findings', closing: `${gate('green')} --since ${safe(d.reviewed_sha)}`, dirty: dirtyLeft, data: S_IMPLEMENT_DATA })
        let r = await repair(`repair-${round}`)
        dirtyLeft = false
        const defects = (r.data && r.data.test_defects) || []
        if (u.red_gate && r.status === 'blocked' && defects.length) {
          // Only the test-writer may change a frozen test: it corrects and re-freezes, once a
          // round (D2), and the repair runs again with the test-writer's word (path 4).
          const t = await gated('test-writer', `test-defects-r${round}`, sid,
            `${where} Delivery failed (${d.state}): ${d.detail} The repairing builder reports these frozen tests as needing a change: ${JSON.stringify(defects)}. ` +
              'Correct each one that must change; if a merge is in progress, resolve its markers in these tests, stage them and commit. For each you leave unchanged, say why in your summary.',
            'red', { phase: 'Deliver', method: 'test-fixes', closing: `${gate('red')} --refreeze` })
          if (t.status !== 'done') return end(t.status === 'failed' ? 'failed' : 'blocked', stepLost(t))
          r = await repair(`repair-${round}-again`, ` The test-writer answered your report of frozen tests: ${t.summary}`)
        }
        if (r.status !== 'done') return end(r.status === 'failed' ? 'failed' : 'blocked', stepLost(r))
        head = r.head
        const g = takeGreen(r, true) // the repair's --since result names the files it changed (D8)
        must = (g && g.changed_files) || []
        repaired = true
      } else { // no repair: the delivery data's own items and patch are the scoped loop's (D17)
        patch = d.diff_patch || patch
        must = d.changed_files || []
      }
      // Only the loop behind a repair whose delivery answered `conflict` carries the answer's
      // clause (ORCH-645): a `ci_failed` or `review_stale` round, and an answer that names
      // nothing, are tasked as on the base. The clause runs from its opening words to the
      // detail's end; the sentence that carries it is built in the review loop.
      const detailText = String(d.detail || '')
      const broughtClause = d.state === 'conflict' && detailText.includes(MERGE_BRINGS_IN)
        ? detailText.slice(detailText.indexOf(MERGE_BRINGS_IN)) : ''
      const v = await review(round + 1, d.reviewed_sha, 2, must, 0, broughtClause)
      if (v.fixerStopped) return end('blocked', v.fixerStopped)
      // Loop 1's mapping holds here too (D2, path 6): no_result ends failed, with --outcome failed.
      if (v.outcome !== 'converged') return end(v.outcome === 'failed' ? 'failed' : 'blocked', `Review of the repair did not converge (${v.reason}).`)
      advised.push(...v.advisory); advice = advisoryWords(advised, u.waived || []) // ORCH-2298, the repair's loop joins the first's
      if (repaired && u.demo_required) { // evidence again for a demo story: the head moved (D9)
        phase('Evidence')
        const ev = await evidence(round + 1)
        dirtyLeft = false
        if (ev.status !== 'done') return end(ev.status === 'failed' ? 'failed' : 'blocked', stepLost(ev))
      }
    }
  }
  // A run that starts with the story already delivered (ORCH-61) names the merge too, whichever
  // session delivered it: the fields are the closure's delivery.merged_sha and delivery.pr, read
  // back through the delivery's own re-attach answer — the record stands, only the idempotent
  // cleanup and event finish (path 12). Not a second delivery and not u.head: the survey's unit
  // row carries no fields of its own (open_pr is written empty, and its head is the branch tip
  // where the worktree survived the cleanup), so both on the row is a named hunk for the
  // survey's owner, and this reads what the tool answers today. An answer without 'merged'
  // (a lost clerk answer, twice, or a refused re-attach) ends done with the fields empty and a
  // summary that says so — the head is never taken for the merge (fix-story-resume-C1-1).
  if (u.position === 'delivered') {
    phase('Deliver')
    const d = await relay('deliver-1', sid, `vsdd story deliver --story ${sid} --run ${RUN.id} --wait 540 --json`, S_DELIVERY, 'Deliver')
    if (d.state === 'merged') { out.pr = d.pr; out.merged_sha = d.merged_sha }
    else return end('done', `Story ${sid} is delivered; its merge could not be read back (${d.error || d.state || 'no answer'}).`)
  }
  // ORCH-64: a delivery by pull request merges on the remote and moves no local branch — the tool
  // reads the remote's branch for its next base — so the pr summary says where the merge is and
  // what was not moved, in words that leave nothing to run; the local summary is unchanged. The
  // answer carries no branch name, so the sentence names none.
  return end('done', `Story ${sid} is merged at ${out.merged_sha}${advice}.` +
    (out.pr
      ? ` Pull request ${out.pr}. The merge is on the remote's branch: a delivery by pull request does not move the local branch of that name, and the factory reads the remote's. Nothing is left to run.`
      : ''))

} catch (e) {
  return end('failed', `The script stopped on an error: ${String(e && e.message || e).slice(0, 300)}`)
}