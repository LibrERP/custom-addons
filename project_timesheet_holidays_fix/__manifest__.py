# © 2026 Andrei Levin - Codebeex srl (www.codebeex.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
# noinspection PyStatementEffect
{
    'name': 'Project Timesheet Holidays - Public Holiday Hours Fix',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Time Off',
    'summary': 'Compute public holiday timesheet hours in the calendar '
               'timezone and recompute existing holiday timesheets.',
    'description': """
Project Timesheet Holidays - Public Holiday Hours Fix
=====================================================

Standard ``project_timesheet_holidays`` computes the hours of the timesheet
lines generated for public holidays (``resource.calendar.leaves`` without
resource) by calling ``_attendance_intervals_batch`` with ``tz=utc``.

For **flexible hours** calendars the work intervals are built per *UTC day*
and then grouped per *local* day. For a timezone ahead of UTC (e.g.
Europe/Rome) a holiday starting at local midnight (23:00 UTC) gets the
last hour of the previous UTC day added to it:

* when the holiday is the first of a batch (employee calendar change,
  employee (re)activation) the line gets ``8 + (1h - 1µs) = 8.9999999997``
  hours;
* when the holiday is computed alone (holiday creation) it gets only
  ``1h - 1µs``.

The fix
-------

``_work_time_per_day`` now asks the calendar intervals in the **calendar
timezone** instead of UTC, so days are split on local midnight. For regular
(non flexible) calendars this also places attendances at their real local
hours.

Recompute
---------

The action **Recompute holiday timesheets** (Employees, select the
employees, *Actions* menu) recomputes the hours of the existing public holiday
timesheet lines of the selected employees and corrects the ones that differ.
Only employees on a flexible hours calendar (the ones affected) are touched;
the employee calendar valid at the line date is used.
""",
    'author': 'Codebeex srl',
    'website': 'https://github.com/LibrERP/custom-addons',
    'license': 'AGPL-3',
    'depends': [
        'project_timesheet_holidays',
    ],
    'data': [
        'data/ir_actions_server.xml',
    ],
    'installable': True,
    'application': False,
}
