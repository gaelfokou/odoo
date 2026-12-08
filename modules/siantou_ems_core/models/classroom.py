# -*- coding: utf-8 -*-

from odoo import fields, models, api
from odoo.exceptions import UserError, ValidationError
from odoo.tools import unique
import logging

_logger = logging.getLogger(__name__)


class Campus(models.Model):
    _name = 'siantou.ems.core.campus'
    _description = 'Campus'

    code = fields.Char(
        string='Code',
        required=True
    )

    name = fields.Char(
        string='Nom',
        required=True
    )

    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)

    def _default_year(self):
        year = self.env['siantou.ems.core.year'].sudo().search([
            ('active_user_ids', '=', self.env.user.id),
        ], limit=1)
        if not year:
            year = self.env['siantou.ems.core.year'].sudo().search([('is_active', '=', True)], limit=1)
        return year

    year_id = fields.Many2one(
        'siantou.ems.core.year',
        string='Année académique',
        default=_default_year,
        required=True
    )

    _sql_constraints = [
        ('unique_code_year', 'unique(code,year_id)', 'Le code d\'un campus ne peut être lié à une même année académique qu\'une seule fois.')
    ]


class Building(models.Model):
    _name = 'siantou.ems.core.building'
    _description = 'Bâtiment'

    code = fields.Char(
        string='Code',
        required=True
    )

    name = fields.Char(
        string='Nom',
        required=True
    )

    address_id = fields.Many2one(
        'siantou.ems.core.campus',
        string='Campus',
        required=True,
    )

    school_ids = fields.Many2many('siantou.ems.core.school', 'school_building_rel', 'building_id', 'school_id', string='Écoles')

    device_ids = fields.Many2many('biometric.device.details', 'device_building_rel', 'building_id', 'device_id', string='Biometric Devices')

    is_active = fields.Boolean(string='Actif ?', default=True)

    def _default_year(self):
        year = self.env['siantou.ems.core.year'].sudo().search([
            ('active_user_ids', '=', self.env.user.id),
        ], limit=1)
        if not year:
            year = self.env['siantou.ems.core.year'].sudo().search([('is_active', '=', True)], limit=1)
        return year

    year_id = fields.Many2one(
        'siantou.ems.core.year',
        string='Année académique',
        default=_default_year,
        required=True
    )

    _sql_constraints = [
        ('unique_code_year', 'unique(code,year_id)', 'Le code d\'un bâtiment ne peut être lié à une même année académique qu\'une seule fois.')
    ]


class Classroom(models.Model):
    _name = 'siantou.ems.core.building.classroom'
    _description = 'Salle de classe'

    code = fields.Char(
        string='Code',
        required=True
    )

    name = fields.Char(
        string='Nom',
        required=True,
        index=True,
        translate=True
    )

    building_id = fields.Many2one(
        'siantou.ems.core.building',
        string='Bâtiment',
        required=True,
        index=True
    )

    capacity = fields.Integer(
        string='Capacité',
        required=True,
        default=60
    )

    timetable_ids = fields.One2many(
        'siantou.ems.timetable.timetable',
        string='Emplois du temps',
        compute='_compute_timetables'
    )

    is_cours_active = fields.Boolean(string='Actif pour les cours ?', default=False)

    is_examen_active = fields.Boolean(string='Actif pour les examens ?', default=False)

    def _default_year(self):
        year = self.env['siantou.ems.core.year'].sudo().search([
            ('active_user_ids', '=', self.env.user.id),
        ], limit=1)
        if not year:
            year = self.env['siantou.ems.core.year'].sudo().search([('is_active', '=', True)], limit=1)
        return year

    year_id = fields.Many2one(
        'siantou.ems.core.year',
        string='Année académique',
        default=_default_year,
        required=True
    )

    _sql_constraints = [
        ('unique_code_year', 'unique(code,year_id)', 'Le code d\'une salle de classe ne peut être lié à une même année académique qu\'une seule fois.')
    ]

    @api.constrains('capacity')
    def _check_capacity(self):
        for record in self:
            if record.capacity <= 0:
                raise ValidationError('La capacité doit être supérieure à 0')

    @api.depends('is_cours_active')
    def _compute_timetables(self):
        # Recherche des emplois du temps qui correspondent à la salle de classe
        for record in self:
            timetables = self.env['siantou.ems.timetable.timetable'].search([
                ('classroom_id', '=', record.id),
                '|',
                '&',
                '&',
                ('group_id.is_active', '=', True),
                ('group_id.is_submit', '=', False),
                ('group_id.status', '=', 'valid'),
                '&',
                '&',
                '&',
                ('group_parent_id.is_active', '=', True),
                ('group_parent_id.is_submit', '=', False),
                ('group_parent_id.status', '=', 'valid'),
                ('group_id.status', '=', 'valid'),
            ])

            # Affecter les emplois du temps trouvés à l'attribut timetable_ids
            record.timetable_ids = timetables

    @api.onchange('is_cours_active')
    def _onchange_timetables(self):
        # Recherche des emplois du temps qui correspondent à la salle de classe
        for record in self:
            timetables = self.env['siantou.ems.timetable.timetable'].search([
                ('classroom_id', '=', record.id),
                '|',
                '&',
                '&',
                ('group_id.is_active', '=', True),
                ('group_id.is_submit', '=', False),
                ('group_id.status', '=', 'valid'),
                '&',
                '&',
                '&',
                ('group_parent_id.is_active', '=', True),
                ('group_parent_id.is_submit', '=', False),
                ('group_parent_id.status', '=', 'valid'),
                ('group_id.status', '=', 'valid'),
            ])

            # Affecter les emplois du temps trouvés à l'attribut timetable_ids
            record.timetable_ids = timetables

    def action_open_filter(self):
        view_id = self.env.ref('siantou_ems_core.classroom_filter_wizard').id
        return {
            'name': 'Filtre des salles de classe',
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'classroom.filter.wizard',
            'views': [(view_id, 'form')],
            'view_id': view_id,
            'target': 'new',
            'context': {
                'default_status': None,
            },
        }

    def action_reset_filter(self):
        self.env['ir.config_parameter'].sudo().set_param(f'siantou.filter_user_{self.env.user.id}', '')
        action = self.env.ref('siantou_ems_core.action_show_classroom').read()[0]
        action.update({
            'target': 'main',
        })
        return action

    def action_print_pdf(self):
        active_ids = self.env.context.get('active_ids', [])
        if len(active_ids) == 0:
            raise ValidationError('Aucune donnée sélectionnée!')
        classrooms = self.env['siantou.ems.core.building.classroom'].browse(active_ids)
        classrooms = list(classrooms)
        report_data = self.env['classroom.print.wizard'].create({})
        domains = [
            ('id', 'in', active_ids)
        ]
        data = report_data.print_classroom_report_data(domains=domains)

        if len(data['docdata']['classroom_data']) == 0:
            raise ValidationError('Aucune donnée trouvée!')
        report_action = self.env.ref('siantou_ems_core.action_report_classroom')
        report_action.update({
            'name': 'Salles de classe PDF',
        })
        return report_action.report_action(self, data=data)
