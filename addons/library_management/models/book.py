from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date


class LibraryBook(models.Model):
    _name = 'library.book'
    _description = 'Library Book'

    name = fields.Char(string="Title", required=True)
    isbn = fields.Char(string="ISBN")
    publish_date = fields.Date(string="Publish Date")
    
    # زيدو فوق state
    price_per_day = fields.Float(string="Prix par jour (MAD)", default=5.0)
    penalty_per_day = fields.Float(string="Pénalité/jour (MAD)", default=2.0)

    state = fields.Selection([
        ('available', 'Available'),
        ('borrowed', 'Borrowed'),
        ('lost', 'Lost')
    ], default='available')

    # Relations (Sprint 3)
    author_id = fields.Many2one('library.author', string="Author")
    category_ids = fields.Many2many('library.category', string="Categories")

    # Computed field (Sprint 4)
    age_days = fields.Integer(string="Age (Days)", compute="_compute_age_days")

    # -----------------------
    # COMPUTE METHOD
    # -----------------------
    @api.depends('publish_date')
    def _compute_age_days(self):
        for book in self:
            if book.publish_date:
                book.age_days = (date.today() - book.publish_date).days
            else:
                book.age_days = 0

    # -----------------------
    # CONSTRAINT (ISBN UNIQUE)
    # -----------------------
    @api.constrains('isbn')
    def _check_isbn_unique(self):
        for book in self:
            if book.isbn:
                existing = self.search_count([
                    ('isbn', '=', book.isbn),
                    ('id', '!=', book.id)
                ])
                if existing:
                    raise ValidationError("ISBN must be unique!")

    # -----------------------
    # ACTION BUTTON
    # -----------------------
    def action_lend_book(self):
        for book in self:
            if book.state == 'available':
                book.state = 'borrowed'

                