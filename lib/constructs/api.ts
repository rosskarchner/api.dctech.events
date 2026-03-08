import * as cdk from 'aws-cdk-lib';
import * as apigwv2 from 'aws-cdk-lib/aws-apigatewayv2';
import * as apigwv2_integrations from 'aws-cdk-lib/aws-apigatewayv2-integrations';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import { HttpJwtAuthorizer } from 'aws-cdk-lib/aws-apigatewayv2-authorizers';
import { Construct } from 'constructs';

interface WikiApiProps {
  table: dynamodb.ITable;
  sharedLayer: lambda.ILayerVersion;
  userPoolId: string;
  userPoolClientId: string;
}

export class WikiApi extends Construct {
  public readonly httpApi: apigwv2.HttpApi;
  public readonly authorizer: HttpJwtAuthorizer;

  constructor(scope: Construct, id: string, props: WikiApiProps) {
    super(scope, id);

    const issuer = `https://cognito-idp.us-east-1.amazonaws.com/${props.userPoolId}`;

    this.authorizer = new HttpJwtAuthorizer('CognitoAuthorizer', issuer, {
      jwtAudience: [props.userPoolClientId],
    });

    this.httpApi = new apigwv2.HttpApi(this, 'HttpApi', {
      apiName: 'WikiEventsApi',
      corsPreflight: {
        allowMethods: [apigwv2.CorsHttpMethod.ANY],
        allowOrigins: ['*'],
        allowHeaders: ['Content-Type', 'Authorization'],
      },
    });

    const createLambda = (fnId: string, dir: string, file: string) => {
      const fn = new lambda.Function(this, fnId, {
        runtime: lambda.Runtime.PYTHON_3_12,
        code: lambda.Code.fromAsset(`lambda/${dir}`),
        handler: `${file}.handler`,
        environment: {
          TABLE_NAME: props.table.tableName,
        },
        layers: [props.sharedLayer],
        timeout: cdk.Duration.seconds(30),
        memorySize: 256,
      });
      props.table.grantReadWriteData(fn);
      return fn;
    };

    // Categories
    const createCategoryFn = createLambda('CreateCategoryFn', 'categories', 'create');
    const updateCategoryFn = createLambda('UpdateCategoryFn', 'categories', 'update');
    const deleteCategoryFn = createLambda('DeleteCategoryFn', 'categories', 'delete');
    const listCategoriesFn = createLambda('ListCategoriesFn', 'categories', 'list');
    const getCategoryFn = createLambda('GetCategoryFn', 'categories', 'get');

    this.httpApi.addRoutes({
      path: '/categories',
      methods: [apigwv2.HttpMethod.POST],
      integration: new apigwv2_integrations.HttpLambdaIntegration('CreateCategoryIntegration', createCategoryFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/categories/{categoryId}',
      methods: [apigwv2.HttpMethod.PUT],
      integration: new apigwv2_integrations.HttpLambdaIntegration('UpdateCategoryIntegration', updateCategoryFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/categories/{categoryId}',
      methods: [apigwv2.HttpMethod.DELETE],
      integration: new apigwv2_integrations.HttpLambdaIntegration('DeleteCategoryIntegration', deleteCategoryFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/categories/{categoryId}',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('GetCategoryIntegration', getCategoryFn),
    });
    this.httpApi.addRoutes({
      path: '/categories',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('ListCategoriesIntegration', listCategoriesFn),
    });

    // Groups
    const createGroupFn = createLambda('CreateGroupFn', 'groups', 'create');
    const updateGroupFn = createLambda('UpdateGroupFn', 'groups', 'update');
    const deleteGroupFn = createLambda('DeleteGroupFn', 'groups', 'delete');
    const getGroupFn = createLambda('GetGroupFn', 'groups', 'get');
    const listGroupsFn = createLambda('ListGroupsFn', 'groups', 'list');

    this.httpApi.addRoutes({
      path: '/groups',
      methods: [apigwv2.HttpMethod.POST],
      integration: new apigwv2_integrations.HttpLambdaIntegration('CreateGroupIntegration', createGroupFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/groups/{groupId}',
      methods: [apigwv2.HttpMethod.PUT],
      integration: new apigwv2_integrations.HttpLambdaIntegration('UpdateGroupIntegration', updateGroupFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/groups/{groupId}',
      methods: [apigwv2.HttpMethod.DELETE],
      integration: new apigwv2_integrations.HttpLambdaIntegration('DeleteGroupIntegration', deleteGroupFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/groups/{groupId}',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('GetGroupIntegration', getGroupFn),
    });
    this.httpApi.addRoutes({
      path: '/groups',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('ListGroupsIntegration', listGroupsFn),
    });

    // Weeks
    const listWeeksFn = createLambda('ListWeeksFn', 'weeks', 'list');
    const getWeekFn = createLambda('GetWeekFn', 'weeks', 'get');

    this.httpApi.addRoutes({
      path: '/weeks',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('ListWeeksIntegration', listWeeksFn),
    });
    this.httpApi.addRoutes({
      path: '/weeks/{weekId}',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('GetWeekIntegration', getWeekFn),
    });

    // Events
    const createEventFn = createLambda('CreateEventFn', 'events', 'create');
    const updateEventFn = createLambda('UpdateEventFn', 'events', 'update');
    const deleteEventFn = createLambda('DeleteEventFn', 'events', 'delete');
    const getEventFn = createLambda('GetEventFn', 'events', 'get');
    const listEventsByWeekFn = createLambda('ListEventsByWeekFn', 'events', 'list_by_week');
    const listUpcomingEventsFn = createLambda('ListUpcomingEventsFn', 'events', 'list_upcoming');
    const listEventsByGroupFn = createLambda('ListEventsByGroupFn', 'events', 'list_by_group');
    const listEventHistoryFn = createLambda('ListEventHistoryFn', 'events', 'list_history');
    const rollbackEventFn = createLambda('RollbackEventFn', 'events', 'rollback');
    const markDuplicateFn = createLambda('MarkDuplicateFn', 'events', 'mark_duplicate');
    const unmarkDuplicateFn = createLambda('UnmarkDuplicateFn', 'events', 'unmark_duplicate');
    const listDuplicatesFn = createLambda('ListDuplicatesFn', 'events', 'list_duplicates');

    this.httpApi.addRoutes({
      path: '/weeks/{weekId}/events',
      methods: [apigwv2.HttpMethod.POST],
      integration: new apigwv2_integrations.HttpLambdaIntegration('CreateEventIntegration', createEventFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/events/{eventId}',
      methods: [apigwv2.HttpMethod.PUT],
      integration: new apigwv2_integrations.HttpLambdaIntegration('UpdateEventIntegration', updateEventFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/events/{eventId}',
      methods: [apigwv2.HttpMethod.DELETE],
      integration: new apigwv2_integrations.HttpLambdaIntegration('DeleteEventIntegration', deleteEventFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/events/{eventId}',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('GetEventIntegration', getEventFn),
    });
    this.httpApi.addRoutes({
      path: '/weeks/{weekId}/events',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('ListEventsByWeekIntegration', listEventsByWeekFn),
    });
    this.httpApi.addRoutes({
      path: '/events/upcoming',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('ListUpcomingEventsIntegration', listUpcomingEventsFn),
    });
    this.httpApi.addRoutes({
      path: '/groups/{groupId}/events',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('ListEventsByGroupIntegration', listEventsByGroupFn),
    });
    this.httpApi.addRoutes({
      path: '/events/{eventId}/history',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('ListEventHistoryIntegration', listEventHistoryFn),
    });
    this.httpApi.addRoutes({
      path: '/events/{eventId}/rollback',
      methods: [apigwv2.HttpMethod.POST],
      integration: new apigwv2_integrations.HttpLambdaIntegration('RollbackEventIntegration', rollbackEventFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/events/{eventId}/duplicate',
      methods: [apigwv2.HttpMethod.POST],
      integration: new apigwv2_integrations.HttpLambdaIntegration('MarkDuplicateIntegration', markDuplicateFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/events/{eventId}/duplicate',
      methods: [apigwv2.HttpMethod.DELETE],
      integration: new apigwv2_integrations.HttpLambdaIntegration('UnmarkDuplicateIntegration', unmarkDuplicateFn),
      authorizer: this.authorizer,
    });
    this.httpApi.addRoutes({
      path: '/events/{eventId}/duplicates',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('ListDuplicatesIntegration', listDuplicatesFn),
    });

    // History
    const listSiteHistoryFn = createLambda('ListSiteHistoryFn', 'history', 'list_site');

    this.httpApi.addRoutes({
      path: '/history',
      methods: [apigwv2.HttpMethod.GET],
      integration: new apigwv2_integrations.HttpLambdaIntegration('ListSiteHistoryIntegration', listSiteHistoryFn),
    });
  }
}
