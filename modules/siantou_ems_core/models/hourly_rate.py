# -*- coding: utf-8 -*-

from odoo import models, fields, api, tools, _
from odoo.exceptions import UserError, ValidationError
import psycopg2
from odoo.tools import unique
import re
import logging

_logger = logging.getLogger(__name__)


class HourlyRate(models.Model):
    _name = 'siantou.ems.core.hourly.rate'
    _description = 'Taux horaire'
    _inherit=['mail.thread', 'mail.activity.mixin',]

    name = fields.Char(
        string='Nom',
        compute='_compute_name',
        store=True,
    )

    school_id = fields.Many2one(
        'siantou.ems.core.school',
        string='École',
        required=True,
        ondelete='cascade'
    )

    cycle_id = fields.Many2one(
        'oe.school.course',
        string='Cursus ou Cycle',
        required=True,
        ondelete='cascade'
    )

    diplome_availability_id = fields.Many2one(
        'hr.education.diplome.availability',
        'Diplôme disponible',
        required=True,
        ondelete='cascade'
    )

    level_id = fields.Many2one(
        'siantou.ems.core.level',
        string='Niveau',
        required=True,
        ondelete='cascade'
    )

    type_cour = fields.Selection([
            ('cj', 'Cours du jour'),
            ('cs', 'Cours du soir'),
        ],
        string='Type de cours',
        default='cj',
    )

    rate = fields.Float(
        string='Taux',
        default=0.0,
        required=True
    )

    teacher_hourly_rate_ids = fields.One2many(
        'siantou.ems.core.teacher.hourly.rate',
        'hourly_rate_id',
        'Taux horaires de l\'enseignant'
    )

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
        ('unique_school_cycle_level_diplome_availability_year', 'unique(school_id,cycle_id,level_id,diplome_availability_id,year_id)', 'L\'école, le cursus ou cycle, le niveau, le diplôme, et l\'année académique doivent être uniques.'),
    ]

    @api.depends('school_id', 'cycle_id', 'diplome_availability_id', 'level_id', 'type_cour')
    def _compute_name(self):
        for record in self:
            school_name = record.school_id.name if record.school_id.id else ''
            cycle_name = record.cycle_id.name if record.cycle_id.id else ''
            diplome_availability_name = record.diplome_availability_id.name if record.diplome_availability_id.id else ''
            level_name = record.level_id.name if record.level_id.id else ''
            level_name = re.sub(r'Niveau ', '', level_name)
            type_cour_name = record.type_cour if record.type_cour == 'cs' else ''
            name = '{} - {} - {} - {} - {}'.format(school_name, cycle_name, diplome_availability_name, level_name, type_cour_name)
            while True:
                if name.startswith(' - '):
                    name = re.sub('^ - ', ' ', name)
                elif name.endswith(' - '):
                    name = re.sub(' - $', ' ', name)
                elif name.find(' -  - ') != -1:
                    name = name.replace(' -  - ', ' - ')
                elif name.find('  ') != -1:
                    name = name.replace('  ', ' ')
                else:
                    break
            name = name.strip()
            name = name.upper()
            record.name = name

    @api.onchange('school_id', 'cycle_id', 'diplome_availability_id', 'level_id', 'type_cour')
    def _onchange_name(self):
        for record in self:
            record._compute_name()

    def update_hourly_rate(self, hourly_rate):
        try:
            hourly_rate.write({
                'cycle_id': hourly_rate.cycle_id.id,
            })
            for teacher_hourly_rate_id in hourly_rate.teacher_hourly_rate_ids:
                teacher_hourly_rate_id.write({
                    'hourly_rate_id': teacher_hourly_rate_id.hourly_rate_id.id,
                })
            # self.env.cr.commit()
        except psycopg2.errors.NotNullViolation as error:
            _logger.info(f'----------- tototototototo Exception {error} -----------')
        except psycopg2.Error as error:
            _logger.info(f'----------- tototototototo Exception {error} -----------')
        except Exception as error:
            _logger.info(f'----------- tototototototo Exception {error} -----------')

    def action_update_all_hourly_rate(self):
        active_ids = self.env.context.get('active_ids', [])
        if len(active_ids) == 0:
            raise ValidationError('Aucune donnée sélectionnée!')
        hourly_rates = self.env['siantou.ems.core.hourly.rate'].browse(active_ids)
        hourly_rates = list(hourly_rates)


        for hourly_rate in hourly_rates:
            self.update_hourly_rate(hourly_rate)

        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }


class TeacherHourlyRate(models.Model):
    _name = 'siantou.ems.core.teacher.hourly.rate'
    _description = 'Taux horaire de l\'enseignant'
    _inherit=['mail.thread', 'mail.activity.mixin',]

    name = fields.Char(
        string='Nom',
        compute='_compute_name',
        store=True,
    )

    employee_id = fields.Many2one(
        'hr.employee',
        'Enseignant',
        required=True,
        ondelete='cascade',
        domain=[('is_teacher', '=', True)]
    )

    subject_id = fields.Many2one(
        'siantou.ems.core.subject',
        string='Cours',
        required=True,
        ondelete='cascade'
    )

    hourly_rate_id = fields.Many2one(
        'siantou.ems.core.hourly.rate',
        string='Taux horaire',
        required=True,
        ondelete='cascade'
    )

    type_cour = fields.Selection([
            ('cj', 'Cours du jour'),
            ('cs', 'Cours du soir'),
        ],
        string='Type de cours',
        related='hourly_rate_id.type_cour',
    )

    rate = fields.Float(
        string='Taux',
        default=0.0,
        required=True
    )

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
        ('unique_employee_subject_hourly_rate_year', 'unique(employee_id,subject_id,hourly_rate_id,year_id)', 'L\'enseignant, le cours, le taux horaire, et l\'année académique doivent être uniques.'),
    ]

    subject_id_domain = fields.Binary(compute='_compute_subject_domain', default=[])

    @api.depends('employee_id')
    def _compute_subject_domain(self):
        for record in self:
            domain = []
            if record.employee_id.id:
                subject_ids = record.employee_id.subject_ids.ids
                domain = [
                    ('id', 'in', subject_ids)
                ]
            record.subject_id_domain = domain

    @api.onchange('employee_id')
    def _onchange_employee(self):
        for record in self:
            record.subject_id = None

    @api.depends('employee_id', 'subject_id', 'hourly_rate_id')
    def _compute_name(self):
        for record in self:
            employee_name = record.employee_id.name if record.employee_id.id else ''
            subject_name = record.subject_id.name if record.subject_id.id else ''
            hourly_rate_name = record.hourly_rate_id.name if record.hourly_rate_id.id else ''
            name = '{} - {} - {}'.format(employee_name, subject_name, hourly_rate_name)
            while True:
                if name.startswith(' - '):
                    name = re.sub('^ - ', ' ', name)
                elif name.endswith(' - '):
                    name = re.sub(' - $', ' ', name)
                elif name.find(' -  - ') != -1:
                    name = name.replace(' -  - ', ' - ')
                elif name.find('  ') != -1:
                    name = name.replace('  ', ' ')
                else:
                    break
            name = name.strip()
            name = name.upper()
            record.name = name

    @api.onchange('employee_id', 'subject_id', 'hourly_rate_id')
    def _onchange_name(self):
        for record in self:
            record._compute_name()

    @api.onchange('hourly_rate_id')
    def _onchange_rate(self):
        for record in self:
            record.rate = record.hourly_rate_id.rate
