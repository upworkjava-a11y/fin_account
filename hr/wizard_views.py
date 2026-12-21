"""Electronic labour contract wizard (HR 2 TZ)."""

from __future__ import annotations

import copy
import json
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from . import contract_texts as T
from .access import demo_seed, guest_stop
from .contracts import (
    STEP_FIELDS,
    STEP_KEYS,
    STEP_TITLES,
    _money,
    apply_step,
    build_contract_blocks,
    build_hire_order_blocks,
    default_data,
    day_hours,
    org_profile,
    step_list,
    time_options,
)
from .doc_utils import add_document, create_employee_from_stored, salary_text
from .models import EmployeeDocument, HireDraft, HrOrder, LaborContract, Workplace
from .org import next_prefixed_number, number_taken
from .pdfgen import render_pdf
from .services import format_date, parse_date
from .views import _hire_clear, _hire_get

EC_KEY = 'hr_ec'


def _seat_stamp(workplace) -> str:
    return '|'.join([
        str(workplace.id),
        workplace.department.name_uz,
        workplace.title_uz,
        workplace.classifier_title or '',
        f'{workplace.stavka:.2f}',
        workplace.salary_mode,
        '' if workplace.salary_amount is None else f'{workplace.salary_amount:.0f}',
    ])


def _sync_seat(data, workplace):
    """Seat fields are always read from the workplace, never from a stale draft copy."""
    data['workplace_id'] = workplace.id
    data['department'] = workplace.department.name_uz
    data['position'] = workplace.title_uz
    data['classifier_title'] = workplace.classifier_title
    data['stavka'] = f'{workplace.stavka:.2f}'
    data['seat_stamp'] = _seat_stamp(workplace)


def _ec_all(request):
    return request.session.get(EC_KEY) or {}


def _ec_get(request, workplace_id):
    draft = _ec_all(request).get(str(workplace_id))
    if draft:
        return draft
    saved = HireDraft.objects.filter(workplace_id=workplace_id).first()
    if saved and saved.contract_draft:
        data = _ec_all(request)
        data[str(workplace_id)] = saved.contract_draft
        request.session[EC_KEY] = data
        request.session.modified = True
        return saved.contract_draft
    return None


def _ec_save(request, workplace_id, draft):
    data = _ec_all(request)
    data[str(workplace_id)] = draft
    request.session[EC_KEY] = data
    request.session.modified = True
    # database copy: "Qoralama saqlash" must survive logout / session expiry
    HireDraft.objects.filter(workplace_id=workplace_id).update(contract_draft=draft)


def _ec_clear(request, workplace_id):
    data = _ec_all(request)
    data.pop(str(workplace_id), None)
    request.session[EC_KEY] = data
    request.session.modified = True
    HireDraft.objects.filter(workplace_id=workplace_id).update(contract_draft={})


def _context_base(workplace, stored):
    candidate = ' '.join(
        p for p in [stored.get('last_name'), stored.get('first_name'), stored.get('middle_name')] if p
    )
    return {'workplace': workplace, 'candidate': candidate, 'hr_mode': 'cards'}


def _load(request, workplace_id):
    workplace = get_object_or_404(Workplace.objects.select_related('department'), pk=workplace_id)
    stored = _hire_get(request, workplace_id)
    if not stored or stored.get('hire_mode') != LaborContract.MODE_ELECTRONIC:
        return workplace, None, 'start'
    if workplace.status != Workplace.STATUS_VACANT:
        return workplace, stored, 'busy'
    return workplace, stored, None


@require_http_methods(['GET', 'POST'])
def hire_eform(request, workplace_id):
    """Pick one of the four electronic contract types."""
    demo_seed(request)
    workplace, stored, problem = _load(request, workplace_id)
    if problem == 'start':
        return redirect('hr_hire', workplace_id=workplace_id)
    if problem == 'busy':
        messages.error(request, 'Bu ish o‘rni band.')
        return redirect('hr_employees')

    draft = _ec_get(request, workplace_id)
    selected = draft['form_type'] if draft else 1

    if request.method == 'POST':
        try:
            form_type = int(request.POST.get('form_type') or 0)
        except ValueError:
            form_type = 0
        if form_type not in STEP_KEYS:
            messages.error(request, 'Shartnoma turini tanlang.')
        else:
            if not draft or draft['form_type'] != form_type:
                number = next_prefixed_number('E-')
                data = default_data(form_type, workplace, stored, number)
                _sync_seat(data, workplace)
                draft = {
                    'form_type': form_type,
                    'done': [],
                    'data': data,
                }
                _ec_save(request, workplace_id, draft)
            return redirect('hr_econtract_step', workplace_id=workplace_id, step=1)

    ctx = _context_base(workplace, stored)
    ctx.update({
        'types': [(n, T.CONTRACT_TITLES[n], T.CONTRACT_DESC[n]) for n in sorted(T.CONTRACT_TITLES)],
        'selected': selected,
    })
    return render(request, 'hr/hire_eform.html', ctx)


@require_http_methods(['GET', 'POST'])
def econtract_step(request, workplace_id, step):
    demo_seed(request)
    workplace, stored, problem = _load(request, workplace_id)
    if problem == 'start':
        return redirect('hr_hire', workplace_id=workplace_id)
    if problem == 'busy':
        messages.error(request, 'Bu ish o‘rni band.')
        return redirect('hr_employees')
    draft = _ec_get(request, workplace_id)
    if not draft:
        return redirect('hr_hire_eform', workplace_id=workplace_id)

    form_type = draft['form_type']
    keys = STEP_KEYS[form_type]
    if step < 1 or step > len(keys):
        raise Http404
    done = set(draft.get('done', []))
    # allow only the next not-yet-finished step or earlier ones
    first_open = next((i + 1 for i in range(len(keys)) if (i + 1) not in done), len(keys) + 1)
    if step > first_open:
        messages.error(request, 'Avval oldingi qadamni to‘ldiring.')
        return redirect('hr_econtract_step', workplace_id=workplace_id, step=first_open)

    key = keys[step - 1]
    d = draft['data']
    previous_stamp = d.get('seat_stamp')
    _sync_seat(d, workplace)
    seat_updated = bool(previous_stamp and previous_stamp != d.get('seat_stamp'))
    if seat_updated:
        messages.info(request, 'Ish o‘rni ma’lumotlari yangilandi. Bo‘lim, lavozim va stavka qayta olindi.')
        _ec_save(request, workplace_id, draft)
    errors: list[str] = []

    if request.method == 'POST':
        action = request.POST.get('action', 'next')
        if action == 'reset':
            fresh = default_data(form_type, workplace, stored, d.get('number', 'E-1'))
            for field in STEP_FIELDS[key]:
                d[field] = copy.deepcopy(fresh[field])
            done.discard(step)
            draft['done'] = sorted(done)
            _ec_save(request, workplace_id, draft)
            messages.success(request, 'Sahifa tozalandi.')
            return redirect('hr_econtract_step', workplace_id=workplace_id, step=step)

        errors = apply_step(key, request.POST, d, form_type)
        # steps 2+ show the contract number in the page header ("E-1 -сон меҳнат шартномаси")
        header_number = (request.POST.get('number_hdr') or '').strip()
        if step > 1 and header_number:
            d['number'] = header_number[:30]
        if action == 'draft':
            _ec_save(request, workplace_id, draft)
            messages.success(request, 'Qoralama saqlandi. Keyinroq davom ettirishingiz mumkin.')
            return redirect('hr_econtract_step', workplace_id=workplace_id, step=step)
        if not errors:
            done.add(step)
            draft['done'] = sorted(done)
            _ec_save(request, workplace_id, draft)
            if step == len(keys):
                return redirect('hr_econtract_preview', workplace_id=workplace_id)
            return redirect('hr_econtract_step', workplace_id=workplace_id, step=step + 1)
        _ec_save(request, workplace_id, draft)

    steps = step_list(form_type)
    for s in steps:
        s['done'] = s['n'] in done
        s['enabled'] = s['n'] <= first_open
        s['current'] = s['n'] == step

    ctx = _context_base(workplace, stored)
    e4 = d.get('e4', {})
    ctx.update({
        'form_type': form_type,
        'form_title': T.CONTRACT_TITLES[form_type],
        'step': step,
        'step_key': key,
        'step_title': STEP_TITLES[key],
        'steps': steps,
        'total_steps': len(keys),
        'prev_step': step - 1 if step > 1 else None,
        'd': d,
        'errors': errors,
        'regions': T.REGIONS,
        'districts_json': json.dumps(T.DISTRICTS, ensure_ascii=False),
        'employer_positions': T.EMPLOYER_POSITIONS,
        'basis_main': T.BASIS_MAIN,
        'basis_external': T.BASIS_EXTERNAL,
        'basis_other': T.BASIS_OTHER,
        'hours_modes': T.HOURS_MODES,
        'shift_types': T.SHIFT_TYPES,
        'weekdays': T.WEEKDAYS,
        'times': time_options(),
        'pay_methods': [m for m in T.PAY_METHODS if not (form_type == 2 and m[0] == 'piece')],
        'pay_units': T.PAY_UNITS_SEASONAL if form_type == 3 else T.PAY_UNITS_MICRO,
        'allowance_groups': T.ALLOWANCE_GROUPS,
        'allowance_other': T.ALLOWANCE_OTHER,
        'emp_rights': T.EMPLOYEE_RIGHTS,
        'emp_duties': T.EMPLOYEE_DUTIES,
        'er_rights': T.EMPLOYER_RIGHTS,
        'er_duties': T.EMPLOYER_DUTIES_MICRO if form_type == 4 else T.EMPLOYER_DUTIES_FULL,
        'extra_fixed_e1': T.EXTRA_FIXED_E1,
        'extra_fixed_e3': T.EXTRA_FIXED_E3,
        'extra_e2_13': T.EXTRA_E2_13,
        'extra_e2_tail': T.EXTRA_E2_FIXED_TAIL,
        'extra_e4_18': T.EXTRA_E4_18,
        'notice_terms': T.NOTICE_TERMS,
        'e4_basis': [(c, t, p, e4.get('basis', {}).get(c, {})) for c, t, p in T.E4_BASIS],
        'e4_duties': [(c, t, p, e4.get('duty', {}).get(c, {})) for c, t, p in T.E4_DUTIES],
        'e4_sev': [(c, t, e4.get('sev', {}).get(c, {})) for c, t in T.E4_SEVERANCE],
        'e4_comp': [(c, t, e4.get('comp', {}).get(c, {})) for c, t in T.E4_COMPENSATION],
        'days_view': [dict(r, h=day_hours(r)) for r in d.get('days', [])],
    })
    return render(request, 'hr/econtract/wizard.html', ctx)


def _blocks_for(draft):
    return build_contract_blocks(draft['form_type'], draft['data'])


@require_http_methods(['GET', 'POST'])
def econtract_preview(request, workplace_id):
    demo_seed(request)
    workplace, stored, problem = _load(request, workplace_id)
    if problem == 'start':
        return redirect('hr_hire', workplace_id=workplace_id)
    if problem == 'busy':
        messages.error(request, 'Bu ish o‘rni band.')
        return redirect('hr_employees')
    draft = _ec_get(request, workplace_id)
    if not draft:
        return redirect('hr_hire_eform', workplace_id=workplace_id)
    keys = STEP_KEYS[draft['form_type']]
    missing = [i + 1 for i in range(len(keys)) if (i + 1) not in set(draft.get('done', []))]
    if missing:
        messages.error(request, 'Avval barcha qadamlarni to‘ldiring.')
        return redirect('hr_econtract_step', workplace_id=workplace_id, step=missing[0])

    d = draft['data']
    _sync_seat(d, workplace)
    errors: list[str] = []
    contract_date = parse_date(d.get('date', ''))
    order_form = {
        'order_number': f"BY-{HrOrder.objects.count() + 1:03d}",
        'order_date': d.get('date', ''),
    }

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'draft':
            messages.success(request, 'Shartnoma qoralama sifatida saqlandi. Ish o‘rni qatoridagi “Qoralamani davom ettirish” tugmasi orqali davom ettirishingiz mumkin.')
            return redirect(f"{reverse('hr_employees')}?dept={workplace.department_id}")
        # HR3: "Saqlash" persists card + PDFs while my.mehnat.uz "Xodim bilan kelishish" stays disabled.
        if action in ('save', 'send'):
            blocked = guest_stop(request, reverse('hr_econtract_preview', args=[workplace_id]))
            if blocked:
                return blocked
            order_form['order_number'] = (request.POST.get('order_number') or '').strip()
            order_form['order_date'] = (request.POST.get('order_date') or '').strip()
            order_date = parse_date(order_form['order_date'])
            if not order_form['order_number']:
                errors.append('Buyruq raqami majburiy.')
            elif number_taken(order_form['order_number']):
                errors.append('Bu buyruq raqami allaqachon ishlatilgan.')
            if not order_date:
                errors.append('Buyruq sanasi noto‘g‘ri.')
            if contract_date and order_date and order_date < contract_date:
                errors.append('Buyruq sanasi mehnat shartnomasi tuzilgan sanadan oldin bo‘lishi mumkin emas.')
            if not errors:
                emp = _finalize(request, workplace, stored, draft, order_form['order_number'], order_date)
                _ec_clear(request, workplace_id)
                _hire_clear(request, workplace_id)
                messages.success(
                    request,
                    'Shartnoma saqlandi. Shartnoma va ishga qabul qilish buyrug‘i xodim kartochkasiga PDF sifatida yozildi.',
                )
                return redirect(reverse('hr_employee_card', args=[emp.pk]) + '?tab=docs')

    ctx = _context_base(workplace, stored)
    ctx.update({
        'form_type': draft['form_type'],
        'form_title': T.CONTRACT_TITLES[draft['form_type']],
        'steps': [{'n': s['n'], 'title': s['title'], 'done': True, 'enabled': True, 'current': False} for s in step_list(draft['form_type'])],
        'd': d,
        'blocks': _blocks_for(draft),
        'order_form': order_form,
        'errors': errors,
        'last_step': len(keys),
    })
    return render(request, 'hr/econtract/preview.html', ctx)


def econtract_pdf(request, workplace_id):
    workplace, stored, problem = _load(request, workplace_id)
    draft = _ec_get(request, workplace_id)
    if problem or not draft:
        raise Http404
    _sync_seat(draft['data'], workplace)
    blocks = _blocks_for(draft)
    title = f"{draft['data'].get('number')}-son mehnat shartnomasi"
    pdf = render_pdf(title, blocks, footer='FinAccount.uz — mehnat shartnomasi (qoralama)')
    resp = HttpResponse(pdf, content_type='application/pdf')
    resp['Content-Disposition'] = f'attachment; filename="{draft["data"].get("number", "contract")}.pdf"'
    return resp


def _finalize(request, workplace, stored, draft, order_number, order_date):
    d = draft['data']
    _sync_seat(d, workplace)
    form_type = draft['form_type']
    org = org_profile()
    contract_date = parse_date(d.get('date', '')) or date.today()
    start_date = parse_date(d.get('start_date', '')) or contract_date
    end_date = None if d.get('indefinite') else parse_date(d.get('end_date', ''))
    try:
        stavka = Decimal(str(d.get('stavka', '1')).replace(',', '.'))
    except Exception:
        stavka = workplace.stavka
    employee = create_employee_from_stored(workplace, stored, start_date)
    external = d.get('basis') == T.BASIS_EXTERNAL
    schedule = {
        'hours_mode': d.get('hours_mode', ''),
        'week_days': d.get('week_days', ''),
        'week_hours': d.get('week_hours', ''),
        'leave_main': d.get('leave_main', ''),
        'leave_extra': d.get('leave_extra', ''),
    }
    contract = LaborContract.objects.create(
        workplace=workplace,
        employee=employee,
        mode=LaborContract.MODE_ELECTRONIC,
        form_type=form_type,
        contract_number=d.get('number', ''),
        contract_date=contract_date,
        end_date=end_date,
        indefinite=bool(d.get('indefinite')),
        contract_type=LaborContract.TYPE_EXTERNAL if external else LaborContract.TYPE_MAIN,
        start_date=start_date,
        stavka=stavka,
        order_number=order_number,
        order_date=order_date,
        status='sent',
        data=schedule,
    )
    workplace.status = Workplace.STATUS_OCCUPIED
    workplace.stavka = stavka
    # The salary agreed in the contract becomes the seat's oklad (shown in the personnel list).
    amount_fields = ['status', 'stavka']
    if d.get('pay_method') == 'tariff':
        workplace.salary_mode = Workplace.SALARY_STAFF
        workplace.salary_amount = None
        amount_fields += ['salary_mode', 'salary_amount']
    elif d.get('pay_method', 'fixed') == 'fixed' or form_type in (3, 4):
        amount = _money(str(d.get('pay_amount', '')))
        if amount and amount > 0:
            workplace.salary_mode = Workplace.SALARY_AMOUNT
            workplace.salary_amount = amount
            amount_fields += ['salary_mode', 'salary_amount']
    workplace.save(update_fields=amount_fields)
    HrOrder.objects.create(
        number=order_number,
        date=order_date,
        employee_name=employee.full_name,
        order_type=f'Ishga qabul qilish (elektron shartnoma {d.get("number")})',
        status='Yuborilgan',
        workplace=workplace,
    )
    add_document(
        employee,
        EmployeeDocument.KIND_CONTRACT,
        f'{d.get("number")}-son mehnat shartnomasi (elektron)',
        build_contract_blocks(form_type, d),
        number=d.get('number', ''),
        doc_date=contract_date,
        status='Xodimga imzo uchun yuborilgan',
    )
    add_document(
        employee,
        EmployeeDocument.KIND_ORDER_HIRE,
        f'Ishga qabul qilish buyrug‘i № {order_number}',
        build_hire_order_blocks(
            org=org,
            number=order_number,
            order_date=format_date(order_date),
            city=d.get('region', 'Toshkent shahri'),
            employee=employee,
            workplace=workplace,
            contract_number=d.get('number', ''),
            contract_date=format_date(contract_date),
            start_date=format_date(start_date),
            stavka=f'{stavka:.2f}',
            salary_text=salary_text(workplace),
            basis=f'elektron mehnat shartnomasi № {d.get("number")}',
        ),
        number=order_number,
        doc_date=order_date,
        status='Imzolangan',
    )
    return employee
