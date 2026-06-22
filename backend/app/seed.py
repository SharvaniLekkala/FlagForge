import uuid
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.core import security
from app.db.session import SessionLocal, engine, Base

def init_db(db: Session) -> None:
    # Create tables
    Base.metadata.create_all(bind=engine)

    # Create demo organisation
    organisation_in = schemas.OrganisationCreate(
        name="Demo Organisation",
        slug="demo-org"
    )
    organisation = crud.organisation.get_by_slug(db, slug=organisation_in.slug)
    if not organisation:
        organisation = crud.organisation.create(db, obj_in=organisation_in)
    else:
        print(f"Organisation with slug {organisation_in.slug} already exists.")

    # Create demo project
    project_in = schemas.ProjectCreate(
        name="Demo Project",
        key="demo-project",
        organisation_id=organisation.id
    )
    project = crud.project.get_by_key_and_organisation(
        db, key=project_in.key, organisation_id=organisation_in.organisation_id
    )
    if not project:
        project = crud.project.create(db, obj_in=project_in)
    else:
        print(f"Project with key {project_in.key} already exists in organisation {organisation_in.slug}.")

    # Create demo environments
    environment_in_prod = schemas.EnvironmentCreate(
        name="Production",
        sdk_key=uuid.uuid4(),  # We'll generate a random one
        project_id=project.id
    )
    environment_in_dev = schemas.EnvironmentCreate(
        name="Development",
        sdk_key=uuid.uuid4(),
        project_id=project.id
    )
    environment_prod = crud.environment.get_by_sdk_key(db, sdk_key=environment_in_prod.sdk_key)
    if not environment_prod:
        environment_prod = crud.environment.create(db, obj_in=environment_in_prod)
    else:
        print(f"Environment with SDK key {environment_in_prod.sdk_key} already exists.")
    environment_dev = crud.environment.get_by_sdk_key(db, sdk_key=environment_in_dev.sdk_key)
    if not environment_dev:
        environment_dev = crud.environment.create(db, obj_in=environment_in_dev)
    else:
        print(f"Environment with SDK key {environment_in_dev.sdk_key} already exists.")

    # Create demo flags
    flags_data = [
        {
            "key": "new-checkout-flow",
            "name": "New Checkout Flow",
            "description": "A new checkout flow for the e-commerce site.",
            "flag_type": schemas.FlagType.BOOLEAN,
        },
        {
            "key": "checkout-button-text",
            "name": "Checkout Button Text",
            "description": "The text on the checkout button.",
            "flag_type": schemas.FlagType.STRING,
        },
        {
            "key": "enable-recommendations",
            "name": "Enable Recommendations",
            "description": "Show product recommendations on the homepage.",
            "flag_type": schemas.FlagType.BOOLEAN,
        },
        {
            "key": "max-items-in-cart",
            "name": "Max Items in Cart",
            "description": "Maximum number of items allowed in the shopping cart.",
            "flag_type": schemas.FlagType.NUMBER,
        },
        {
            "key": "feature-flags-config",
            "name": "Feature Flags Configuration",
            "description": "JSON configuration for advanced feature flags.",
            "flag_type": schemas.FlagType.JSON,
        },
    ]

    for flag_data in flags_data:
        flag_in = schemas.FlagCreate(
            **flag_data,
            project_id=project.id
        )
        flag = crud.flag.get_by_key_and_project(db, key=flag_in.key, project_id=flag_in.project_id)
        if not flag:
            flag = crud.flag.create(db, obj_in=flag_in)
        else:
            print(f"Flag with key {flag_in.key} already exists in project {project_in.key}.")

    # Create default flag configurations for the environments
    # We'll create configurations for each flag in each environment
    for flag in crud.flag.get_multi_by_project(db, project_id=project.id):
        for env in [environment_prod, environment_dev]:
            flag_config = (
                db.query(models.FlagConfiguration)
                .filter(models.FlagConfiguration.flag_id == flag.id)
                .filter(models.FlagConfiguration.environment_id == env.id)
                .first()
            )
            if not flag_config:
                # Create a default configuration
                flag_config_in = schemas.FlagConfigurationCreate(
                    enabled=False if flag.key != "enable-recommendations" else True,  # Enable one flag by default
                    default_value=False if flag.flag_type == schemas.FlagType.BOOL else (
                        "" if flag.flag_type == schemas.FlagType.STRING else (
                            0 if flag.flag_type == schemas.FlagType.NUMBER else {}
                        )
                    ),
                    targeting_rules=[],
                    percentage_rollout=None,
                )
                flag_config = crud.flag_configuration.create(db, obj_in=flag_config_in)
                # Associate the flag and environment
                flag_config.flag_id = flag.id
                flag_config.environment_id = env.id
                db.add(flag_config)
                db.commit()
                db.refresh(flag_config)
            else:
                print(f"Flag configuration for flag {flag.key} and environment {env.name} already exists.")

    # Create a demo user
    user_in = schemas.UserCreate(
        email="demo@example.com",
        password="demopassword",
        role=schemas.UserRole.OWNER
    )
    user = crud.user.get_by_email(db, email=user_in.email)
    if not user:
        hashed_password = security.get_password_hash(user_in.password)
        user_in.hashed_password = hashed_password
        user = crud.user.create(db, obj_in=user_in)
    else:
        print(f"User with email {user_in.email} already exists.")

    print("Database seeded successfully.")


if __name__ == "__main__":
    db = SessionLocal()
    init_db(db)