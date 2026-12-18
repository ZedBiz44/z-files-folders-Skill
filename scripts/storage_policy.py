"""Decide whether a file deserves Drive storage and which folder it belongs in.

Read-only helper. It encodes the Files & Folders Guide rules. It does not read Drive.
"""
import argparse
import json

SAVE_QUESTIONS = {
    'continue': 'Will someone need it to continue the assignment?',
    'reproduce': 'Will someone need it to reproduce the finished work?',
    'deliverable': 'Is it an approved deliverable?',
    'evidence': 'Does it prove a decision or approval?',
    'reusable': 'Is it a reusable asset?',
}

ROLES = ('inspection', 'preview', 'voice', 'voice-test', 'graphic-standalone',
         'graphic-video-component', 'source', 'working', 'deliverable', 'record')

WORKSPACE = 'Temporary-Workspace'
ASSIGNMENT_FOLDERS = {
    'source': 'Source-Files',
    'working': 'Working-Files',
    'record': 'Assignment-Records',
}


def deserves_storage(**answers):
    """Return True only when at least one save question is answered yes.
    Every question must be answered yes or no. Unknown keys are rejected."""
    missing = [k for k in SAVE_QUESTIONS if k not in answers]
    unknown = [k for k in answers if k not in SAVE_QUESTIONS]
    if missing or unknown:
        raise ValueError('Answer all five questions with yes or no: ' + ', '.join(missing + unknown))
    for key, value in answers.items():
        if value not in ('yes', 'no', True, False):
            raise ValueError('Use yes or no for ' + key)
    return any(v in ('yes', True) for v in answers.values())


def decide(role, approved=False, keep=False, ongoing_value=False):
    """Map one file's role to a folder name and a reason.
    approved applies to deliverable roles. keep applies to voice-test.
    ongoing_value applies to inspection files."""
    if role not in ROLES:
        raise ValueError('Unknown role: ' + str(role))
    if role == 'inspection':
        if ongoing_value:
            return {'folder': 'Assignment-Records', 'reason': 'Inspection evidence that still has value for a decision or a fix'}
        return {'folder': WORKSPACE, 'reason': 'Disposable inspection file: contact sheet, frame grab, check image or test crop. It never goes to Drive'}
    if role == 'preview':
        return {'folder': WORKSPACE, 'reason': 'Temporary preview, not for Drive'}
    if role == 'voice':
        return {'folder': 'Shared-Assets', 'reason': 'Reusable voice or voice reference. Assignments link to it with a shortcut'}
    if role == 'voice-test':
        if keep:
            return {'folder': 'Working-Files/Audio', 'reason': 'Assignment-specific voice test worth keeping'}
        return {'folder': WORKSPACE, 'reason': 'Disposable voice test, not for Drive'}
    if role == 'graphic-standalone':
        return {'folder': 'Z1GC assignment', 'reason': 'Graphic useful on its own belongs in the graphic creation area. A video uses a shortcut'}
    if role == 'graphic-video-component':
        return {'folder': 'Z1VC assignment', 'reason': 'Image made only as part of a video stays with that video assignment'}
    if role in ASSIGNMENT_FOLDERS:
        return {'folder': ASSIGNMENT_FOLDERS[role], 'reason': 'Standard assignment folder for ' + role}
    if role == 'deliverable':
        if approved:
            return {'folder': 'Approved-Files', 'reason': 'Approved master or approved web or social version. Decide by use and approval, not by filename or size'}
        return {'folder': 'Review-Files', 'reason': 'Waiting for approval. Decide by use and approval, not by filename or size'}
    raise ValueError('Unhandled role: ' + role)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--role', choices=ROLES)
    parser.add_argument('--approved', action='store_true')
    parser.add_argument('--keep', action='store_true')
    parser.add_argument('--ongoing-value', action='store_true')
    parser.add_argument('--save-check', nargs='+', metavar='KEY=yes|no',
                        help='continue reproduce deliverable evidence reusable')
    args = parser.parse_args()
    try:
        if args.save_check:
            answers = {}
            for pair in args.save_check:
                key, _, value = pair.partition('=')
                answers[key] = value.lower()
            save = deserves_storage(**answers)
            print(json.dumps({'save': save, 'folder': 'see storage policy' if save else WORKSPACE,
                              'reason': 'At least one save question is yes' if save else
                              'No save question is yes. Keep it in the temporary workspace'}))
            return 0
        if not args.role:
            raise ValueError('Supply --role or --save-check')
        print(json.dumps(decide(args.role, args.approved, args.keep, args.ongoing_value)))
        return 0
    except ValueError as error:
        print(json.dumps({'error': str(error)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
