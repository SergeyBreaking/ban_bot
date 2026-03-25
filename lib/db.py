from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import create_engine, desc, asc, DateTime, String, Integer, or_, cast, Column, Integer, ForeignKey, Float, Text
from contextlib import contextmanager
from config.main import *
import json

Session = sessionmaker()
Base = declarative_base()
engine = create_engine(
    k_config['db_config'],
    pool_pre_ping=True,
    pool_recycle=300
)
Session.configure(bind=engine)
session = Session()


@contextmanager
def session_scope():
    session = Session()
    try:
        yield session
        session.commit()
    except:
        session.rollback()
        raise
    finally:
        session.close()


class UsersModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String(555), default='')
    user_id = Column(String(555), default='')
    user_etap = Column(String(555), default='')
    message_load_id = Column(String(555), default='')
    is_admin = Column(Integer, default=0)

    @staticmethod
    def get_user(name, user_id):
        with session_scope() as session:
            user = session.query(UsersModel).filter_by(user_id=user_id).first()
            if not user:
                u = UsersModel(
                    name=name,
                    user_id=str(user_id)
                )
                session.add(u)
                session.commit()
                return UsersModel.get_user_info(u)
            else:
                return UsersModel.get_user_info(user)

    @staticmethod
    def set_field(user_id, name, value):
        with session_scope() as session:
            session.query(UsersModel).filter_by(id=int(user_id)).update({
                name: value
            })
            session.commit()

    @staticmethod
    def get_user_info(user):
        return {
            'id': user.id,
            'name': user.name,
            'user_id': user.user_id,
            'user_etap': user.user_etap,
            'message_load_id': user.message_load_id,
            'is_admin': user.is_admin
        }

    @staticmethod
    def get_field(user_id, name, is_json=False):
        with session_scope() as session:
            user = session.query(UsersModel).filter_by(id=int(user_id)).first()
            if user:
                try:
                    if is_json:
                        return json.loads(UsersModel.get_user_info(user)[name])
                    else:
                        return UsersModel.get_user_info(user)[name]
                except:
                    print('отсутствует поле')
                    return ''

    @staticmethod
    def get_admins(session):
        users = session.query(UsersModel).filter_by(is_admin=1).all()
        return users

    @staticmethod
    def change_user_status(session, name_or_id, status):
        user = session.query(UsersModel).filter(or_(UsersModel.user_id == str(name_or_id), UsersModel.name == str(name_or_id))).first()
        if not user:
            return False
        else:
            user.is_admin = status
            session.commit()
            return True


class UsersBannedModel(Base):
    __tablename__ = "users_ban"

    id = Column(Integer, primary_key=True)
    name = Column(String(555), default='')
    user_id = Column(String(555), default='')
    is_banned = Column(Integer, default=0)
    chat_ids = Column(Text, default='{"ban_chats": []}')
    descr = Column(String, nullable=False, default='-')

    @staticmethod
    def get_name_id_user(session, user_name_id):
        user = (
            session.query(UsersBannedModel)
            .filter(
                or_(UsersBannedModel.user_id == str(user_name_id), UsersBannedModel.name == str(user_name_id))
            )).first()

        # if len(user_name_id) == 10 and user_name_id.isdigit():
        #     user = user_f.filter_by(user_id=str(user_name_id)).first()
        # else:
        #     user = user_f.filter_by(name=str(user_name_id)).first()

        if not user:
            return False

        return user

    @staticmethod
    def upd_ban_user_descr(session, user_id, descr):
        session.query(UsersBannedModel).filter_by(id=int(user_id)).update({
            'descr': descr
        })
        session.commit()

    @staticmethod
    def add_user(session, user_name_id, descr='-'):
        user = UsersBannedModel.get_name_id_user(session, user_name_id)

        if not user:
            if 7 <= len(user_name_id) <=11 and user_name_id.isdigit():
                u = UsersBannedModel(
                    user_id=str(user_name_id),
                    is_banned=1,
                    descr=descr
                )
            else:
                u = UsersBannedModel(
                    name=user_name_id,
                    is_banned=1,
                    descr=descr
                )

            session.add(u)
            session.commit()
            return u
        else:
            session.query(UsersBannedModel).filter_by(id=user.id).update({
                'is_banned': 1,
                'descr': descr
            })
            session.commit()
            return user

    @staticmethod
    def unban_user(session, user_name_id):
        user = UsersBannedModel.get_name_id_user(session, user_name_id)

        if not user:
            return False
        else:
            session.query(UsersBannedModel).filter_by(id=user.id).update({
                'is_banned': 0,
                # 'chat_ids': '{"ban_chats": []}'
            })
            session.commit()

        return user


    @staticmethod
    def get_all_banned_users():
        users = session.query(UsersBannedModel).filter_by(is_banned=1).order_by('id').all()
        users_arr = list()
        for user in users:
            users_arr.append(user)

        return users_arr


UsersModel.metadata.create_all(engine)
UsersBannedModel.metadata.create_all(engine)