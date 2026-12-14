export const meta = {
  name: 'discover',
  description: 'Scan for research opportunities and rank ideas, or assess one idea, brief or request for the market',
  whenToUse: 'Scan: collect configured sources, research lanes, synthesize candidates, score and register ideas. Assess: one market check of an idea, a brief or a request text.',
  phases: [
    { title: 'Survey' }, { title: 'Collect' }, { title: 'Research' }, { title: 'Synthesize' },
    { title: 'Score' }, { title: 'Register' }, { title: 'Briefs' }, { title: 'Close' },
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

// The discover workflow (SP/workflows/discover.md): scan (collect, research lanes, synthesize,
// score, register, briefs) and assess (research, synthesize), then the close. Rows of the plan
// (widen/wave-3/wf-spike-discover.md 3.2). Every step but a relay goes through step(); the
// relays are the survey, collect, register and the close. Text the script sends travels by
// parseArgs, enc and JSON.stringify only: an idea rides the prompt inline, its candidate rides
// the command line percent-encoded (D6, 5.4).

RUN.wf = 'discover'
const a = parseArgs(args, 'subject', ['mode', 'repo'])

// Literals of the script (D11): the reply keys the two commands print (commands/discover-collect.md
// and commands/idea-register.md, all required), and the shape of the synthesis answer. Tied to
// the spec pages by tests/lint/test_discover_workflow.py::test_relay_literals.
const OUT_COLLECT = {
  type: 'object', required: ['ok', 'state', 'files', 'sources', 'error'],
  properties: { ok: { type: 'boolean' }, state: { type: 'string' }, files: { type: 'array' }, sources: { type: 'array' }, error: { type: 'string' } },
}
const OUT_REGISTER = {
  type: 'object', required: ['ok', 'code', 'ideas', 'registered', 'duplicates', 'cooldown', 'problems', 'error'],
  properties: {
    ok: { type: 'boolean' }, code: { type: 'string' }, ideas: { type: 'array' }, registered: { type: 'integer' },
    duplicates: { type: 'integer' }, cooldown: { type: 'integer' }, problems: { type: 'array' }, error: { type: 'string' },
  },
}
const DATA_CANDIDATES = {
  type: 'object', required: ['candidates'],
  properties: {
    candidates: {
      type: 'array', maxItems: 12,
      items: {
        type: 'object', required: ['title', 'summary'],
        properties: { title: { type: 'string', maxLength: 150 }, summary: { type: 'string', maxLength: 600 } },
      },
    },
  },
}

const out = { status: '', summary: '', progress: false, decisions: [], next: { kind: '' } }
let IDEAS = []
let SUBJECT = ''
let MODE = 'scan'
let surveyNext = { kind: '' }
let collectedNote = ''
let leftOut = []
// co-final-product-167-C1-1: the summary the run composed its 'Left out' note into, taken at the
// compose; end() reads the note's presence from this, never from the summary's text, so a step's
// own summary holding the words 'Left out' cannot read as the run's note.
let noteSummary = ''

const result = () => ({
  workflow: 'discover',
  subject: SUBJECT,
  status: out.status,
  summary: String(out.summary || '').slice(0, 600),
  progress: out.progress,
  decisions: out.decisions,
  next: out.next,
  ideas: IDEAS,
  counts: { agents: RUN.agents, spikes: RUN.spikes },
})

// The close's word kept whole (WR-wf-spike-discover-C2-1): given a summary and the close's
// word — a refusal's reason, the missing tool's remedy, the sentence that the checkpoint did
// not answer, the run's 'Left out' note — the word rides whole after the summary and the
// summary is what is cut, so no word is ever cut in its middle and result()'s own cut never
// bites a composed summary.
//
// The run's 'Left out' note is the word that gives way (the ruling on ORCH-1144, way (b),
// 2026-12-07): the close's word — the remedy, the lock sentence, a refusal's reason — is the
// summary's last word and rides whole, and where the 600 characters hold neither it is the
// note that gives way, ended at the last whole word within them, never a part of a word. What
// stands before the note is cut as fitSummary always cut it. cutNoteAlone is the one home of
// that whole-word cut: fitLeftOut hands it every note that leaves no room, and fitSummary
// applies it to the note a caller locates in the summary at noteAt when the close's word cuts
// into it. Where not even the note's marker and one whole word fit, no part of the note is
// composed. A close's word is never cut here: a word of 599 or 600 characters stands alone
// and whole, a word over 600 is its own first 600 characters, and a note still owed is not
// composed.
const NOTE_MARK = 'Left out: '
// The cut examines every case, not the split of a word alone (co-final-product-211-C1-1): a
// cut that lands on a space — on one inside the marker too — ends the kept text at that space,
// and whatever survives is composed only when the marker is followed by a whole word, so no
// bare 'Left' or 'Left out:' is ever left in front of the close's word.
const cutNoteAlone = (note, budget) => {
  if (note.length <= budget) return note
  const end = note[budget] === ' ' ? budget : note.lastIndexOf(' ', budget - 1)
  const kept = end > 0 ? note.slice(0, end).trimEnd() : ''
  return kept.slice(NOTE_MARK.length).trim() ? kept : ''
}
// The note's compose (the two step sites and end()'s owed note): the note that fits behind
// the summary leaves the summary what is cut, as fitSummary always cut it; a note that leaves
// no room stands alone, ended at a whole word.
const fitLeftOut = (summary, note) => {
  const sum = String(summary || '').trim()
  if (!sum || 600 - note.length - 1 < 1) return cutNoteAlone(note, 600)
  return fitSummary(summary, note)
}
const fitSummary = (summary, word, noteAt = -1) => {
  const w = String(word || '')
  if (!w) return String(summary || '').slice(0, 600)
  const sum = String(summary || '').trim()
  const room = 600 - w.length - 1
  if (!sum || room < 1) return w.slice(0, 600)
  let head = sum.slice(0, room)
  if (noteAt >= 0 && noteAt < room && room < sum.length) {
    // The cut lands in the run's note standing here, owed or composed earlier: the note gives
    // way at a whole word — and is not composed at all when not even its marker and one word
    // remain. cutNoteAlone is the one home of that cut (the ruling on ORCH-1144; the whole-word
    // cut of a standing note was the confirm of co-final-product-211's finding on it).
    head = sum.slice(0, noteAt) + cutNoteAlone(sum.slice(noteAt), room - noteAt)
  }
  const kept = head.trimEnd()
  return kept ? kept + ' ' + w : w
}

// ------------------------------------------------------------- arguments (D6, M4, M5)

const M4 = (key, x, y, value) => key + ' is "' + x + '" or "' + y + '", not "' + String(value) + '".'
const M5 = 'A scan takes no subject: /vsdd-factory:discover. An assessment takes one: ' +
  '/vsdd-factory:discover mode=assess <idea id | brief | request text>.'

const mode = typeof a.mode === 'string' ? a.mode : ''
if (a.mode !== undefined && a.mode !== '' && mode !== 'scan' && mode !== 'assess') {
  out.status = 'blocked'
  out.summary = M4('mode', 'scan', 'assess', a.mode)
  return result()
}
const subject = typeof a.subject === 'string' ? a.subject.trim() : (a.subject === undefined || a.subject === null ? '' : String(a.subject || ''))
const ID_SHAPE = /^ID-\d+$/
let kind = ''
if (subject) {
  if (ID_SHAPE.test(subject)) kind = 'id'
  else if (subject === 'brief' || /brief\.md$/.test(subject)) kind = 'brief'
  else kind = 'text'
}
if (mode === 'scan' && subject) { out.status = 'blocked'; out.summary = M5; return result() }
if (mode === 'assess' && !subject) { out.status = 'blocked'; out.summary = M5; return result() }
MODE = subject ? 'assess' : 'scan'
SUBJECT = kind === 'id' || kind === 'brief' ? subject : ''

// ------------------------------------------------------------- the survey (A3)

// An unusable repo is refused at the door (R1), as ingest.js refuses its repo:
// dropped silently, the run would ride the default repository.
const M_REPO = "'repo' is a repository name: a letter or digit first, then letters, digits, '.', '_', '-' or '/', and no '..'."
// The repo is ingest.js's rule: the safe shape and never a climb, so 'x/..' is refused too.
if (a.repo !== undefined && a.repo !== '' && (!safe(a.repo) || String(a.repo).includes('..'))) {
  out.status = 'blocked'
  out.summary = M_REPO
  return result()
}

// The one classification of a close answer (3.2; WR-wf-spike-discover-5, -C1-1): the missing
// tool, silence, or an answer. Silence is the relay's own lost answer — RELAY_LOST, the word
// the stamped relay() returns after two dead clerk calls, tied to it by a lint test — or ok
// false with an empty error and no status. Only a silent close is asked once more; an answer
// ends the exchange, its word carried after the summary and its status the run's.
const RELAY_LOST = 'The clerk step returned nothing, twice.'
const closeSilent = (c) => !!c && !c.ok && !c.status &&
  (String(c.error || '') === '' || String(c.error || '') === RELAY_LOST)

const repoPart = safe(a.repo) ? ' --repo ' + safe(a.repo) : ''
// The survey's --subject takes an idea id or the word brief (the real tool
// refuses anything else, exit 2): a brief path rides the prompt alone (5.4, 3.2).
const subjectPart = kind === 'id' ? ' --subject ' + subject
  : (kind === 'brief' ? ' --subject brief' : (kind === 'text' ? ' --request-uri ' + enc(subject) : ''))
const askSurvey = () => relay('survey', SUBJECT,
  'vsdd survey discover' + subjectPart + repoPart + ' --json', S_SURVEY, 'Survey')

phase('Survey')
let s = await askSurvey()
if (!s.workflow && !notOnPath(s)) s = await askSurvey()

const unmet = s.ok ? (s.preconditions || []).filter((p) => !p.met) : []
if (notOnPath(s)) {
  out.status = 'blocked'; out.summary = NOT_ON_PATH_SUMMARY; out.next = s.next || { kind: '' }
  return result()
}
if ((!s.ok || unmet.length) && !s.run_id) {
  out.status = 'blocked'
  out.summary = String(s.error || unmet.map((p) => p.name + ': ' + p.detail).join('; ')).slice(0, 600)
  out.next = s.next || { kind: '' }
  return result()
}

try {
  RUN.id = s.run_id; RUN.dir = s.project_dir; RUN.root = s.plugin_root
  if (!s.ok || unmet.length) {
    return await end('failed', s.error || unmet.map((p) => p.name + ': ' + p.detail).join('; '))
  }
  const override = s.config ? s.config.tier_override : null
  if (override !== null && (typeof override !== 'object' || typeof override.model !== 'string' || typeof override.effort !== 'string')) {
    return await end('blocked', 'The survey answered no usable tier_override; config.tier_override is neither an object with model and effort nor null.')
  }
  RUN.tier = s.config.tier_override || null
  applyLimits(s.limits) // an unknown key throws, and the run closes failed through the catch

  surveyNext = s.next || { kind: '' }
  const done = new Set(s.done || [])
  const frame = s.config && s.config.frame && typeof s.config.frame === 'object' ? s.config.frame : {}
  const ideasDir = typeof frame.ideas_dir === 'string' ? frame.ideas_dir : ''
  // The research reports live where the research-report kind stores them, under
  // .factory (the [research-report] glob, the methods and the researcher's write
  // wall all say .factory/research); the registry's ideas_dir is tied by A3.
  const researchDir = '.factory/research'
  // A3 promised an absolute idea path: the survey's relative ideas_dir rides the run's directory.
  const ideasRoot = ideasDir.startsWith('/') ? ideasDir : (RUN.dir ? RUN.dir + '/' + ideasDir : ideasDir)

  // The subject's file (D6): an idea id reads the idea's file under the frame's ideas_dir; a
  // brief or a path is its own; a text rides inline.
  if (MODE === 'assess' && kind === 'id' && !ideasDir) {
    return await end('blocked', 'the survey gave no ideas_dir')
  }
  const subjectLine = kind === 'id'
    ? 'The idea file to read: ' + ideasRoot + '/' + subject + '.md.'
    : kind === 'brief' ? 'The brief to read: ' + subject + '.' : ''
  const textLine = kind === 'text' ? 'The request from the person: ' + subject + '.' : ''
  const head = [subjectLine, textLine].filter(Boolean).join(' ')

  if (MODE === 'scan') {
    // ------------------------------------------------------- collect (scan)
    phase('Collect')
    const collected = await relay('collect', SUBJECT, 'vsdd discover collect --json', OUT_COLLECT, 'Collect')
    if (!collected.ok && collected.state !== 'failed' && collected.state !== 'nothing_configured') {
      return await end('blocked', String(collected.error || 'discover collect could not run'))
    }
    const rows = Array.isArray(collected.sources) ? collected.sources : []
    const failedSources = rows.filter((r) => r && r.ok === false).map((r) => String(r.name || 'unnamed'))
    const inputs = { market: [], competitors: [], feedback: [], usage: [] }
    for (const r of rows) {
      if (!r || r.ok !== true || !r.path) continue
      const lane = laneOf(String(r.name || ''))
      inputs[lane].push(String(r.path))
    }
    collectedNote = failedSources.length ? ' Sources that failed, read nowhere else: ' + failedSources.join(', ') + '.' : ''

    // ------------------------------------------------------- research lanes (D7)
    phase('Research')
    const laneTask = (lane, method, paths) => 'Research lane ' + lane + '. Method ' + method + '. The signals collected, read these and nothing else: ' +
      JSON.stringify(paths) + '. Research directory: ' + RUN.dir + '/' + researchDir + '.'
    const lanePlans = []
    // market and competitors always run; feedback and usage only when collect stored them an
    // input (D7). A lane already in done is skipped: its signal files are on disk.
    for (const [lane, method] of [['market', 'market-intel'], ['competitors', 'market-intel'], ['feedback', 'discovery'], ['usage', 'discovery']]) {
      const isDesk = lane === 'market' || lane === 'competitors'
      if (!isDesk && !inputs[lane].length) continue
      if (done.has('research-' + lane)) continue
      const task = isDesk && !inputs[lane].length
        ? 'Research lane ' + lane + '. No source is configured; research the lane from public sources. Research directory: ' + RUN.dir + '/' + researchDir + '.'
        : laneTask(lane, method, inputs[lane])
      lanePlans.push({ name: 'research-' + lane, method, task })
    }
    const laneResults = await parallel(lanePlans.map(({ name, method, task }) => async () => ({
      name, r: await step('researcher', name, SUBJECT, task, { phase: 'Research', method }),
    })))
    for (let i = 0; i < laneResults.length; i++) {
      // A stage the platform dropped (its call threw) keeps its name, from the plan it came from.
      const entry = laneResults[i]
      const name = (entry && entry.name) || lanePlans[i].name
      const r = entry ? entry.r : null
      if (!r || r.status !== 'done') {
        return await end('failed', name + ' did not run to done: ' + String((r && r.summary) || 'no result') + '.')
      }
    }

    // ------------------------------------------------------- synthesize (scan, always, D8)
    phase('Synthesize')
    const allInputs = [].concat(inputs.market, inputs.competitors, inputs.feedback, inputs.usage)
    const synth = await step('researcher', 'synthesize', SUBJECT,
      'Turn the collected signals into candidate ideas. The input paths: ' + JSON.stringify(allInputs) + '. ' +
        'The registry of ideas already rejected or deferred: ' + ideasRoot + '. ' +
        'Write the report in ' + RUN.dir + '/' + researchDir + ', then return every candidate in data.candidates.',
      { phase: 'Synthesize', method: 'discovery', data: DATA_CANDIDATES })
    if (synth.status !== 'done') {
      return await end('failed', 'the synthesis did not run to done: ' + String(synth.summary || 'no result') + '.')
    }
    const rawCandidates = synth.data && Array.isArray(synth.data.candidates) ? synth.data.candidates : []
    for (const c of rawCandidates) {
      if (!c || typeof c.title !== 'string' || !c.title.trim()) leftOut.push('a candidate without a usable title')
    }
    const candidates = rawCandidates.filter((c) => c && typeof c.title === 'string' && c.title.trim())
    if (!candidates.length) {
      out.summary = 'The scan found no candidate idea.' + collectedNote
      return await end('blocked', out.summary)
    }

    // ------------------------------------------------------- score (three in parallel, always)
    phase('Score')
    const ideasInline = candidates.map((c, i) => ({ key: 'C' + (i + 1), title: c.title, summary: c.summary }))
    const scorePlans = [
      ['score-product-owner', 'product-owner'], ['score-architect', 'architect'], ['score-adversary', 'adversary'],
    ]
    const scoreResults = await parallel(scorePlans.map(([name, agent]) => async () => ({
      name, r: await step(agent, name, SUBJECT,
        'Score every idea on your own dimensions, one scores entry an idea and a dimension. ' +
          'The ideas, keyed: ' + JSON.stringify(ideasInline) + '.',
        { phase: 'Score', method: 'score-ideas', data: S_SCORE_DATA }),
    })))
    for (let i = 0; i < scoreResults.length; i++) {
      const entry = scoreResults[i]
      const name = (entry && entry.name) || scorePlans[i][0]
      const r = entry ? entry.r : null
      if (!r || r.status !== 'done') {
        return await end('failed', name + ' did not run to done: ' + String((r && r.summary) || 'no result') + '.')
      }
    }
    // D9: the geometric mean of the seven values, rounded to two decimals before it is compared
    // or sent. A value absent, no number or out of the 1 to 10 range: the idea is not
    // registered, named. The range is the script's own branch as well, so a value the step's
    // schema (whose minimum and maximum the lint test_discover_workflow.py::test_score_bounds
    // asserts) should have refused is left out whatever the platform's check enforces.
    const DIMENSIONS = ['value', 'alignment', 'urgency', 'feasibility', 'effort', 'novelty', 'challenge']
    const scored = []
    for (let i = 0; i < candidates.length; i++) {
      const key = 'C' + (i + 1)
      const values = {}
      let usable = true
      for (const entry of scoreResults) {
        if (!entry) continue
        for (const row of ((entry.r.data && entry.r.data.scores) || [])) {
          if (row && row.idea === key && DIMENSIONS.includes(row.dimension) && typeof row.value === 'number' && row.value >= 1 && row.value <= 10 && !(row.dimension in values)) {
            values[row.dimension] = row.value
          }
        }
      }
      if (DIMENSIONS.some((d) => !(d in values))) usable = false
      if (usable) {
        const mean = Math.exp(DIMENSIONS.reduce((acc, d) => acc + Math.log(values[d]), 0) / DIMENSIONS.length)
        const score = Math.round(mean * 100) / 100
        if (!(score > 0)) usable = false
        else scored.push({ title: candidates[i].title, summary: candidates[i].summary, score })
      }
      if (!usable) leftOut.push(key + ' scored incompletely')
    }
    if (!scored.length) {
      // 5.1: no idea scored on every dimension is a blocked run, not a done one.
      out.summary = 'No idea scored on every dimension.'
      if (leftOut.length) {
        out.summary = fitLeftOut(out.summary, 'Left out: ' + [...new Set(leftOut)].join('; ') + '.')
        noteSummary = out.summary
      }
      return await end('blocked', out.summary)
    }
    scored.sort((x, y) => y.score - x.score) // best score first (3.2, register)

    // ------------------------------------------------------- register (scan)
    phase('Register')
    const registryRows = []
    if (scored.length) {
      const cmd = 'vsdd idea register ' + scored.map((c) => '--idea-uri ' + enc(JSON.stringify({ title: c.title, summary: c.summary, score: c.score }))).join(' ') + ' --json'
      const reg = await relay('register', SUBJECT, cmd, OUT_REGISTER, 'Register')
      if (!reg.ok) return await end('blocked', String(reg.error || 'idea register refused the candidates'))
      const rowsOut = Array.isArray(reg.ideas) ? reg.ideas : []
      if (rowsOut.length < scored.length) {
        return await end('blocked', 'idea register answered ' + rowsOut.length + ' rows for ' + scored.length + ' candidates.')
      }
      for (let i = 0; i < scored.length; i++) {
        const row = rowsOut[i] || {}
        if (!safe(String(row.id || ''))) { leftOut.push('an idea whose id is not usable: ' + String(row.id || '(none)')); continue }
        registryRows.push({ ...row, score: scored[i].score, title: scored[i].title })
        IDEAS.push({ id: String(row.id), title: scored[i].title, outcome: String(row.outcome || ''), score: scored[i].score })
      }
    }

    // ------------------------------------------------------- briefs (D10)
    phase('Briefs')
    const briefed = []
    const briefRows = registryRows.filter((row) => row.status === 'proposed' && row.score > 6)
    const briefTargets = briefRows.filter((row) => !done.has('brief-' + row.id))
    const briefJobs = briefTargets.map((row) => async () => {
      const r = await step('researcher', 'brief-' + row.id, SUBJECT,
        'Write the brief of the idea ' + row.id + '. The idea file to read: ' + String(row.path || '') +
          '. Slug for the report file name: idea-' + row.id + '. Report directory: ' + RUN.dir + '/' + researchDir + '.',
        { phase: 'Briefs', method: 'discovery' })
      return { row, r }
    })
    const briefResults = await parallel(briefJobs)
    for (let i = 0; i < briefResults.length; i++) {
      const entry = briefResults[i]
      const row = (entry && entry.row) || briefTargets[i]
      const r = entry ? entry.r : null
      if (!r || r.status !== 'done') {
        return await end('failed', 'the brief of ' + row.id + ' did not run to done: ' + String((r && r.summary) || 'no result') + '.')
      }
      briefed.push(row)
    }
    const countsLine = IDEAS.filter((x) => x.outcome === 'registered').length
    const briefCount = briefed.length
    out.summary = countsLine + ' registered, ' + (SCORED_OF(IDEAS, 'duplicate')) + ' duplicate, ' + (SCORED_OF(IDEAS, 'cooldown')) +
      ' in cool-down; ' + briefCount + ' brief(s).' + collectedNote
    if (leftOut.length) {
      out.summary = fitLeftOut(out.summary, 'Left out: ' + [...new Set(leftOut)].join('; ') + '.')
      noteSummary = out.summary
    }
    out.progress = true
  } else {
    // ------------------------------------------------------- assess (D6, spec assess mode)
    phase('Research')
    if (!done.has('research')) {
      const research = await step('researcher', 'research', SUBJECT,
        head + ' Establish the demand evidence, the alternatives and the risks, and write the report in ' +
          RUN.dir + '/' + researchDir + '.' + (kind === 'text' ? ' The task needs no input file; the request rides above.' : ''),
        { phase: 'Research', method: 'market-intel' })
      if (research.status !== 'done') {
        return await end('failed', 'the research did not run to done: ' + String(research.summary || 'no result') + '.')
      }
    }
    if (!done.has('synthesize')) {
      phase('Synthesize')
      const synth = await step('researcher', 'synthesize', SUBJECT,
        head + ' Write the assessment: go, caution or stop, with the evidence for the word.' +
          (kind === 'text' ? ' Add a draft brief to the report.' : '') + ' Begin your summary with the recommendation.',
        { phase: 'Synthesize', method: 'market-intel' })
      if (synth.status !== 'done') {
        return await end('failed', 'the assessment did not run to done: ' + String(synth.summary || 'no result') + '.')
      }
      out.summary = String(synth.summary || '')
    } else {
      // A resumed assessment has no synthesis summary of its own: say what the run gave.
      out.summary = 'The assessment was already synthesized by an earlier run of this run id; its record holds the summary.'
    }
    out.progress = true
  }
  return await end(out.status || 'done', out.summary)
} catch (e) {
  return await end('failed', 'The script stopped on an error: ' + String(e && e.message || e).slice(0, 300))
}

// The lane a stored source feeds (D7): the name begins with the lane's word, then '.', '_', '-'
// or the end; anything else, "usagex" too, feeds feedback. Market and competitors always run;
// a stored input reaches the lane its source's name begins with.
function laneOf(name) {
  for (const lane of ['usage', 'market', 'competitors']) {
    if (new RegExp('^' + lane + '([._-]|$)').test(name)) return lane
  }
  return 'feedback'
}

function SCORED_OF(ideas, outcomeWord) {
  return ideas.filter((x) => x.outcome === outcomeWord).length
}

// end(): the close. The checkpoint's word is the run's on every path that reached the close
// (3.2); --outcome failed rides the script's own word when the step work failed. One
// classification of the close answer (WR-wf-spike-discover-5, -C1-1): only a silent close is
// asked once more, and the run is failed when it is silent twice; an answer — the missing
// tool, a refusal — ends the exchange at once, its reason carried after the summary.
async function end(word, why) {
  out.status = word
  if (why !== undefined && why !== null && String(why).length) out.summary = String(why).slice(0, 600)
  phase('Close')
  const cmd = 'vsdd checkpoint discover --run ' + RUN.id + (word === 'failed' ? ' --outcome failed' : '') + ' --json'
  let c = await relay('close', SUBJECT, cmd, S_CLOSE, 'Close')
  if (closeSilent(c)) c = await relay('close-2', SUBJECT, cmd, S_CLOSE, 'Close')
  // WR-wf-spike-discover-C2-1: is the run's 'Left out' note in the summary now, before any
  // close compose? Taken here, a close compose that cuts the note's own tail cannot read as
  // 'no note' and so compose the note again over the refusal's reason, which cut the reason in
  // its middle; the note is composed again below only when it was never there. The note is
  // recognised from what was composed (co-final-product-167-C1-1), not from the summary's text:
  // a step's own summary that holds the words 'Left out' is not the run's note.
  const hadNote = noteSummary !== '' && String(out.summary) === noteSummary.slice(0, 600)
  // Where the run's note stands in the summary, so a close's word that cuts into it ends it at
  // a whole word (the ruling on ORCH-1144). Recognised from what was composed (hadNote),
  // located by the marker in the summary it was composed into.
  let noteAt = hadNote ? String(out.summary).trim().lastIndexOf(NOTE_MARK) : -1
  // An owed note composes BEFORE the close's word in every branch (the ruling on ORCH-1144,
  // way (b), 2026-12-07): the close's word — the missing tool's remedy, the sentence that the
  // checkpoint did not answer, a refusal's reason — is the summary's last word and rides
  // whole, and the note is part of the summary it cut. A close that answers with no word of
  // its own composes the owed note last, as before (the landing co-final-product-167-C1-1
  // measured from this line: an assertion that pinned the note after the reason is turned,
  // not deleted — it is the page's old sentence that said this order).
  const oweNote = () => {
    if (hadNote) return noteAt
    if (!leftOut.length) return -1
    out.summary = fitLeftOut(out.summary, 'Left out: ' + [...new Set(leftOut)].join('; ') + '.')
    noteAt = out.summary.trim().lastIndexOf(NOTE_MARK)
    return noteAt
  }
  if (notOnPath(c)) {
    out.status = 'failed'
    const at = oweNote()
    out.summary = fitSummary(out.summary, NOT_ON_PATH_SUMMARY, at)
    out.next = surveyNext
    return result()
  }
  if (closeSilent(c)) {
    // Silence twice: the checkpoint never spoke for this run, whose lock may still be held.
    out.status = 'failed'
    const at = oweNote()
    out.summary = fitSummary(out.summary, 'The checkpoint did not answer for run ' + RUN.id + '; the run lock may still be held.', at)
    out.next = surveyNext
    return result()
  }
  out.status = c.status || (c.ok ? word : 'failed')
  out.progress = c.progress
  if (!c.ok && c.error) {
    // A close that answers with a refusal keeps saying why, after the summary: the owed note
    // composed before it gives way, ended at a whole word, and the reason rides whole.
    const at = oweNote()
    out.summary = fitSummary(out.summary, String(c.error), at)
  } else if (leftOut.length && !hadNote) {
    out.summary = fitLeftOut(out.summary, 'Left out: ' + [...new Set(leftOut)].join('; ') + '.')
  }
  out.decisions = c.decisions || []
  out.next = c.next || surveyNext || { kind: '' }
  out.summary = withStoppedWords(out.status, out.summary, out.next) // ORCH-765: the next step named, the records unread
  return result()
}
