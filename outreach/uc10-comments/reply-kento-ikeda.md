Hi Kento,

Thanks for reading that closely and for the sentinel question. Short answer: I would not pick one. Your two options are the two halves of one fix. Neither half works alone.

Option A's detection half fails. In E8 the workflow tool reported "3/3 tasks succeeded - 100.0%" while all three task_results entries were "completed". The executor at workflow.py:472 sets status to "success" whenever stop_reason is not "error". A tool exception that the agent loop swallows does not set stop_reason to "error". Every status therefore looks honest while the researcher's disk record holds the failure. Checking NodeResult or task_results status cannot see it. The recorded values were:

```
E8 inner_task_status_on_disk = {"researcher": "completed", "calculator": "completed", "writer": "completed"}
E8 inner_workflow_reports_100pct_success = true
E8 inner_actually_failed = true
```

Your option B has the right detector. The error marker is in the disk record:

```
E8 inner_error_marker_in_researcher_disk_text = true
E8 inner_researcher_disk_text = "The explode tool failed with an error: \"RuntimeError - injected tool failure.\""
```

Reporting it as text alone is not enough. Graph completion keys on NodeResult.status rather than prose. A condition predicate does read state.results text, but E8's text was the success sentence and never held the marker. In E7 the error text reached the sink prompt and the Graph still completed. An audit node that only writes "I found an error" ends in the same place.

The combination works: read the disk record to detect the failure and surface it as an agent-level exception so the node becomes FAILED. In the real E7 agent_raise run the inner Swarm went failed and the outer Graph failed. The downstream sink was pruned. A minimal no-LLM Graph probe makes the contrast direct. The disk text is byte-identical in both modes and only the reporting channel changes:

```
--- mode=text_report ---
audit_node_status = "completed"
graph_status = "completed"
downstream_sink_ran = true
--- mode=agent_raise ---
audit_node_status = "failed"
graph_status = "failed"
execution_order = ["audit"]
downstream_sink_ran = false
```

Keep the adapter idea for detection but point it at the on-disk record instead of status. Use the audit node as the place that raises. Status is the wrong sensor in this failure mode. The agent-level exception is the channel the Graph actually reacts to.

Scope note: the contrast above uses a mock node fed with the verbatim E8 disk text, not an end-to-end fix on the real workflow tool. I have not measured how an audit node would locate the workflow's disk path, how it would behave with concurrent tasks or how it would behave on other SDK versions. I have not measured its cost.

Probe and raw output: https://github.com/pinxiong/strands-in-action/tree/master/outreach/uc10-comments
