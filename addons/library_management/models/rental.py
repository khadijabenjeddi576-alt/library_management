from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date

class LibraryRental(models.Model):
    _name = 'library.rental'
    _description = 'Location de livre'
    _order = 'date_start desc, id desc'

    # ===== CHAMPS PRINCIPAUX =====
    name = fields.Char(string="Référence", readonly=True, default="Nouveau")
    book_id = fields.Many2one('library.book', string="Livre", required=True, domain=[('state', '=', 'available')])
    customer_id = fields.Many2one('res.partner', string="Client", required=True)
    date_start = fields.Date(string="Date début", required=True, default=fields.Date.today)
    date_end = fields.Date(string="Date retour prévue", required=True)
    date_return = fields.Date(string="Date retour réelle")
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('active', 'En cours'),
        ('returned', 'Rendu'),
        ('late', 'En retard'),
    ], string="État", default='draft')
    
    invoice_id = fields.Many2one('account.move', string="Facture", readonly=True)
    currency_id = fields.Many2one('res.currency', string="Devise", default=lambda self: self.env.company.currency_id)

    # ===== CHAMPS CALCULÉS =====
    nb_days = fields.Integer(string="Nb jours prévus", compute="_compute_nb_days", store=True)
    rental_price = fields.Float(string="Prix location (MAD)", compute="_compute_rental_price", store=True)
    nb_late_days = fields.Integer(string="Jours de retard", compute="_compute_late", store=True)
    penalty_amount = fields.Float(string="Pénalité retard (MAD)", compute="_compute_late", store=True)
    total_amount = fields.Float(string="Total (MAD)", compute="_compute_total", store=True)

    # ===== FONCTIONS CALCULÉES =====
    @api.depends('date_start', 'date_end')
    def _compute_nb_days(self):
        for rec in self:
            if rec.date_start and rec.date_end:
                if rec.date_end < rec.date_start:
                    raise ValidationError("La date de retour prévue ne peut pas être antérieure à la date de début.")
                delta = rec.date_end - rec.date_start
                rec.nb_days = max(delta.days, 1)
            else:
                rec.nb_days = 0

    @api.depends('nb_days', 'book_id.price_per_day')
    def _compute_rental_price(self):
        for rec in self:
            rec.rental_price = rec.nb_days * (rec.book_id.price_per_day or 0.0)

    @api.depends('date_end', 'date_return', 'book_id.penalty_per_day')
    def _compute_late(self):
        for rec in self:
            if rec.date_return and rec.date_end and rec.date_return > rec.date_end:
                delta = rec.date_return - rec.date_end
                rec.nb_late_days = delta.days
                rec.penalty_amount = delta.days * (rec.book_id.penalty_per_day or 0.0)
            else:
                rec.nb_late_days = 0
                rec.penalty_amount = 0.0

    @api.depends('rental_price', 'penalty_amount')
    def _compute_total(self):
        for rec in self:
            rec.total_amount = rec.rental_price + rec.penalty_amount

    # ===== BOUTONS =====
    def action_confirm(self):
        for rec in self:
            if rec.book_id.state != 'available':
                raise ValidationError(f"Le livre {rec.book_id.name} n'est plus disponible.")
            rec.state = 'active'
            rec.book_id.state = 'borrowed'
            if rec.name == 'Nouveau':
                rec.name = self.env['ir.sequence'].next_by_code('library.rental') or 'LOC/0001'

    def action_return(self):
        for rec in self:
            rec.date_return = date.today()
            rec.book_id.state = 'available'
            if rec.date_return > rec.date_end:
                rec.state = 'late'
            else:
                rec.state = 'returned'

    def action_create_invoice(self):
        self.ensure_one()
        if self.invoice_id:
            raise ValidationError("Une facture existe déjà pour cette location.")

        invoice_lines = [
            (0, 0, {
                'name': f"Location : {self.book_id.name} ({self.nb_days} jours)",
                'quantity': 1,
                'price_unit': self.rental_price,
            })
        ]
        
        if self.penalty_amount > 0:
            invoice_lines.append((0, 0, {
                'name': f"Pénalité de retard : {self.nb_late_days} jours",
                'quantity': 1,
                'price_unit': self.penalty_amount,
            }))

        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.customer_id.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': invoice_lines,
        })
        
        self.invoice_id = invoice.id
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': invoice.id,
            'view_mode': 'form',
            'target': 'current',
        }
        
    def action_view_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
            'target': 'current',
        }