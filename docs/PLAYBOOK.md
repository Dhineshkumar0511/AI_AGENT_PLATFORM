# Agent Tuning & Operations Playbook

## Overview

This playbook provides guidance for tuning AI agent thresholds, configuring retention policies, and following human review standard operating procedures (SOPs).

---

## 1. Agent Threshold Tuning

### Session Monitor Agent

The Session Monitor Agent detects face-away events and tab visibility changes.

| Parameter | Default | Range | Description |
|-----------|---------|-------|-------------|
| `FACE_AWAY_THRESHOLD_SECONDS` | 10 | 5-30 | Minimum duration of face-away to trigger detection |
| `FACE_DETECTION_CONFIDENCE` | 0.8 | 0.5-0.95 | Minimum confidence for face detection |

**Tuning Guidelines:**
- **Lower threshold (5s)**: For high-security exams (certifications, licensing)
- **Higher threshold (20-30s)**: For low-stakes assessments
- **Adjust based on false positive rate**: If honest candidates are flagged, increase threshold

### Integrity Decision Agent

| Parameter | Default | Range | Description |
|-----------|---------|-------|-------------|
| `FACE_AWAY_WARNING_THRESHOLD_SECONDS` | 20 | 15-60 | Face-away duration triggering warning |
| `TAB_SWITCH_WARNING_COUNT` | 3 | 2-10 | Number of tab switches before warning |
| `WARNING_COUNT_FOR_ESCALATION` | 2 | 1-5 | Warnings before escalating to human review |

**Tuning Guidelines:**
- **Stricter settings**: Fewer warnings before escalation for proctored certifications
- **Lenient settings**: More warnings for practice tests or study sessions
- **Monitor false positive rates**: Adjust if too many honest candidates are escalated

### Configuration via Environment Variables

```bash
# In docker-compose.yml or k8s ConfigMap
FACE_AWAY_THRESHOLD_SECONDS=10
FACE_AWAY_WARNING_THRESHOLD_SECONDS=20
TAB_SWITCH_WARNING_COUNT=3
```

---

## 2. Video Retention Policy

### Default Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `VIDEO_RETENTION_DAYS` | 30 | Days to keep video recordings |
| `FLAGGED_SESSION_RETENTION_DAYS` | 90 | Extended retention for flagged sessions |
| `AUDIT_LOG_RETENTION_DAYS` | 365 | Retention for audit logs |

### Compliance Considerations

1. **GDPR**: Max 30 days for non-flagged, explicit consent required
2. **FERPA**: Education records up to 5 years after last attendance
3. **SOC2**: Audit logs minimum 1 year

### Cleanup Script

Run monthly to clean up expired data:

```bash
python scripts/cleanup_expired_data.py --dry-run
python scripts/cleanup_expired_data.py --execute
```

---

## 3. Human Review SOP

### Priority Levels

| Priority | Severity | Response Time | Examples |
|----------|----------|---------------|----------|
| P1 | Critical | < 1 hour | Multiple faces detected, severe violations |
| P2 | High | < 4 hours | Extended face-away + tab switches |
| P3 | Medium | < 24 hours | Multiple warnings issued |
| P4 | Low | < 72 hours | Minor anomalies |

### Review Workflow

1. **Initial Assessment** (2-5 minutes)
   - Review severity and agent decisions
   - Check candidate scores
   - Scan event timeline

2. **Evidence Review** (5-10 minutes)
   - Watch flagged video segments
   - Review code submissions for plagiarism indicators
   - Check timing patterns

3. **Decision Making**
   - **Approve**: No significant integrity concerns
   - **Request Interview**: Ambiguous evidence, need clarification
   - **Reject**: Clear evidence of misconduct

4. **Documentation**
   - Add specific notes explaining decision
   - Reference specific timestamps/events
   - Document mitigating factors

### Decision Guidelines

| Scenario | Recommended Decision |
|----------|---------------------|
| Brief face-away (<30s total), no tab switches | Approve |
| Multiple tab switches, high score | Request Interview |
| Extended face-away during coding | Review code timing carefully |
| Multiple faces detected once | Note in file, likely Approve |
| Multiple faces detected repeatedly | Reject or Interview |
| Perfect score + multiple violations | Request Interview |

---

## 4. Monitoring & Alerts

### Key Metrics to Monitor

```
session_monitor_events_total
integrity_decisions_total
escalations_total
review_queue_size
average_review_time_seconds
false_positive_rate
detection_accuracy
```

### Alert Thresholds

- **Review Queue > 50**: Add reviewers or investigate surge
- **Avg Review Time > 30m**: Check for complex cases or training needs
- **False Positive Rate > 20%**: Tune agent thresholds
- **Detection Rate < 80%**: Review synthetic test performance

---

## 5. Escalation Matrix

| Situation | Action |
|-----------|--------|
| System outage during exam | Invalidate session, offer reschedule |
| Candidate complaint | Senior reviewer re-review |
| Legal/compliance request | Escalate to legal team |
| Technical false positive | Document and adjust thresholds |

---

## 6. Regular Maintenance

### Daily
- Monitor review queue
- Check system health

### Weekly
- Review agent performance metrics
- Update thresholds if needed

### Monthly
- Run data cleanup
- Review false positive/negative rates
- Update training materials

### Quarterly
- Full threshold audit
- Compliance review
- System performance review
